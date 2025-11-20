import json


class ValidationError(Exception):
    def __init__(self, message):
        self.message = message


class WorkflowExcepion(Exception):
    def __init__(self, function_name, code, message, source: dict = {}):
        self.code = code
        self.message = message
        self.function_name = function_name
        # self.source = source

    def __str__(self):
        error = {
            "code": self.code,
            "message": self.message,
            "function_name": self.function_name,
            # "source_payload": self.source
        }
        return json.dumps(error)
