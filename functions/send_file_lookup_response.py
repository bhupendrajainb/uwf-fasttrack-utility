from shared.CustomException import CustomException


def handler(event, context):
    print(f"Received event: {event}")
    raise CustomException("Event message recived", "200", event)
