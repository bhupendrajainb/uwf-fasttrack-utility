import json

def handler(event, context):
    error = event.get('error')
    error_type = error.get('Error')
    if bool(error_type) and error_type == 'CustomException':
        cause = json.loads(error.get('Cause'))
        error_message = eval(cause.get('errorMessage'))
        print(type(error_message))
        print(error_message)
        return error_message[2]

    return event