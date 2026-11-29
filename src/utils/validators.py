def is_valid_email(email):
    import re
    email_regex = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$'
    return re.match(email_regex, email) is not None

def is_valid_password(password):
    return len(password) >= 1

def validate_credentials(email, password):
    if not is_valid_email(email):
        return False, "Invalid email format."
    if not is_valid_password(password):
        return False, "Password must be at least 1 characters long."
    return True, ""