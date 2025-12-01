class CustomException(Exception):
    error_message = ''
    error_code = ''

    def __init__(self, error_message, error_code, extra_field):
        self.error_message = error_message
        self.error_code = error_code
        self.extra_field = extra_field

    def get_error_message(self):
        return self.error_message

    def get_error_code(self):
        return self.error_code

    def get_extra_field(self):
        return self.extra_field
