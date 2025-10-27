import streamlit as st
import re

# This dictionary remains the core mapping for the check digit calculation
CHAR_VALUES = {
    'A': 10, 'B': 12, 'C': 13, 'D': 14, 'E': 15, 'F': 16, 'G': 17, 'H': 18, 
    'I': 19, 'J': 20, 'K': 21, 'L': 23, 'M': 24, 'N': 25, 'O': 26, 'P': 27, 
    'Q': 28, 'R': 29, 'S': 30, 'T': 31, 'U': 32, 'V': 34, 'W': 35, 'X': 36, 
    'Y': 37, 'Z': 38
}

def calculate_check_digit(container_prefix: str) -> str | None:
    """
    Calculates the ISO 6346 check digit (the 11th character) for a container number 
    based on the first 10 characters (4 letters + 6 digits).
    """
    prefix_to_calculate = container_prefix[:10].upper()

    # The calling function ensures the length is 10 and format is correct, 
    # but we add a check here for robustness.
    if not re.fullmatch(r"[A-Z]{4}\d{6}", prefix_to_calculate):
        return None

    total_sum = 0
    weighting_factor = 1 # Starts at 2^0 = 1
    
    for char in prefix_to_calculate:
        value = CHAR_VALUES.get(char)
        
        if value is None:
            value = int(char)
        
        total_sum += value * weighting_factor
        weighting_factor *= 2

    remainder = total_sum % 11
    check_digit = str(remainder) if remainder < 10 else '0'

    return check_digit

def run_validator(container_input: str):
    """
    Core logic, adapted to output results using Streamlit components.
    """
    
    # 1. Normalize Input (Uppercase, Trim whitespace)
    normalized_input = container_input.strip().upper()
    
    # Determine if we need to search for missing digits marked by spaces
    if ' ' in normalized_input:
        
        # === PATH A: BRUTE-FORCE SEARCH FOR MISSING SERIAL DIGITS ===
        
        input_with_placeholders = normalized_input.replace(' ', '?')
        input_length = len(input_with_placeholders)
        
        if input_length > 11:
            st.warning("Input is too long. Truncating to the first 11 characters for validation.")
            input_with_placeholders = input_with_placeholders[:11]
            input_length = 11

        prefix_to_search = input_with_placeholders[:10]
        num_missing = prefix_to_search.count('?')
        
        provided_check_digit = None
        if input_length == 11 and prefix_to_search == input_with_placeholders[:-1] and input_with_placeholders[-1].isdigit():
            provided_check_digit = input_with_placeholders[-1]

        if not re.fullmatch(r"[A-Z]{4}[\d?]{6}", prefix_to_search):
            st.error("The input format is incorrect. Must start with 4 letters followed by 6 positions (digits or spaces).")
            return

        if num_missing == 0:
            st.info("No spaces found in the serial number. Running simple validation.")
            run_validator("".join(normalized_input.split()))
            return

        MAX_MISSING_DIGITS = 3
        if num_missing > MAX_MISSING_DIGITS:
            st.error(f"Too many missing digits ({num_missing}). The search is limited to a maximum of {MAX_MISSING_DIGITS} missing serial digits (1000 possibilities).")
            return

        possible_solutions = []
        missing_indices = [i for i, char in enumerate(prefix_to_search) if char == '?']

        # Recursive search function to try all digits 0-9 in '?' spots
        def recursive_search(current_prefix_list, k):
            if k == num_missing:
                test_prefix = "".join(current_prefix_list)
                check_digit = calculate_check_digit(test_prefix)
                
                if check_digit is None:
                    return

                full_number = f"{test_prefix}{check_digit}"

                if provided_check_digit is None or check_digit == provided_check_digit:
                    possible_solutions.append(full_number)
                return

            current_prefix_list[missing_indices[k]] = '0' 
            for digit in "0123456789":
                current_prefix_list[missing_indices[k]] = digit
                recursive_search(current_prefix_list, k + 1)
        
        st.info(f"🔍 Searching: Found **{num_missing}** missing serial digit(s). Checking **{10**num_missing}** possibilities...")
        
        recursive_search(list(prefix_to_search), 0)
        
        # 4. Output Results
        if possible_solutions:
            st.success(f"✅ Found **{len(possible_solutions)}** Possible Container Number(s):")
            
            # Display results in a structured list
            solutions_list = sorted(list(set(possible_solutions)))
            
            markdown_list = ""
            for solution in solutions_list:
                check_status = f" (Check Digit: **{solution[-1]}**)"
                markdown_list += f"- **`{solution}`** {check_status}\n"
            
            st.markdown(markdown_list)
            
            if len(solutions_list) > 1 and provided_check_digit is None:
                st.warning("Multiple solutions found. Providing the check digit (11th number) will narrow the results.")

        else:
            st.error("❌ No Matches: Could not find a valid container number based on the partial input and ISO 6346 rules.")
            if provided_check_digit:
                 st.warning(f"The provided check digit **{provided_check_digit}** does not match any combination of serial numbers.")
            
    else:
        # === PATH B: SIMPLE VALIDATION / COMPLETION (No missing serial digits) ===
        
        container_input_cleaned = normalized_input
        input_length = len(container_input_cleaned)
        
        if input_length < 10:
             st.error("Input is too short. A container number requires 4 letters and 7 digits (11 characters total).")
             return

        input_for_validation = container_input_cleaned[:11]
        
        if len(input_for_validation) == 11:
            # Case 1: Full 11-character number provided
            provided_check_digit = input_for_validation[-1]
            calculated_check_digit = calculate_check_digit(input_for_validation)
            
            if calculated_check_digit is None:
                st.error("Invalid format: Must be 4 letters followed by 7 digits.")
                return

            if provided_check_digit == calculated_check_digit:
                st.success(f"✅ VALID: The container number **`{input_for_validation}`** is correct.")
            else:
                st.error(f"❌ INVALID: The final check digit is incorrect.")
                st.markdown(f"**Given:** `{input_for_validation}`")
                st.markdown(f"**Correct Check Digit is:** **`{calculated_check_digit}`**")
                st.info(f"The correct number should be: **`{input_for_validation[:-1]}{calculated_check_digit}`**")

        elif len(input_for_validation) == 10:
            # Case 2: 10-character number provided - Missing check digit
            calculated_check_digit = calculate_check_digit(input_for_validation)

            if calculated_check_digit is None:
                st.error("Invalid format: Must be 4 letters followed by 6 digits.")
                return

            st.warning("❓ INCOMPLETE: Missing the 11th check digit.")
            st.success(f"The complete 11-Digit Number is: **`{input_for_validation}{calculated_check_digit}`**")
            st.markdown(f"**(Calculated Check Digit: {calculated_check_digit})**")
        
        elif len(container_input_cleaned) > 11:
            st.warning("Input was too long. Truncated to 11 characters for validation.")
            run_validator(container_input_cleaned[:11]) # Re-run with truncated input


def app():
    """Streamlit Application Entry Point"""
    # Changed 'title' to 'page_title' to resolve the TypeError
    st.set_page_config(page_title="Container Number Validator", layout="centered") 
    st.title("🚢 ISO 6346 Container Number Validator")
    st.markdown("""
        This tool validates a full 11-digit container number or finds missing serial digits 
        based on the international **ISO 6346 Check Digit** rule.
        
        **How to Use:**
        - **Full Number:** Enter `MSKU8818241` to check if it's valid.
        - **Missing Digits:** Use spaces (` `) to indicate missing serial digits, e.g., `MRKU50 897`.
    """)

    container_input = st.text_input(
        "Container Number Input",
        placeholder="e.g., MSKU  1824 1 or MRKU5038975",
        key="container_input"
    )

    if container_input:
        run_validator(container_input)

# Execute the Streamlit app function
if __name__ == "__main__":
    app()
