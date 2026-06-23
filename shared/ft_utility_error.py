from shared.enums.error_enum import ErrorEnum


class FTUtilityError(Exception):
    """
    FastTrack Utility exception backed by a distinct ErrorEnum entry.
    Formats the error message using the enum template and optional additional_info kwargs.
    """

    def __init__(self, error_enum: ErrorEnum, **additional_info):
        self.error_enum = error_enum
        self.error_code = error_enum.error_code
        self.additional_info = additional_info
        self.message = self._format_message()
        super().__init__(self.message)

    def _format_message(self):
        if self.additional_info:
            return self.error_enum.message_template.format(**self.additional_info)
        return self.error_enum.message_template

    def __str__(self):
        return self.message
