import pytest

from shared.enums.error_enum import ErrorEnum
from shared.ft_utility_error import FTUtilityError


class TestFTUtilityError:
    def test_error_without_additional_info(self):
        error = FTUtilityError(ErrorEnum.MISSING_RESPONSE_QUEUE)
        assert error.error_code == 'FTIR001'
        assert error.message == 'responseQueue is required in the request'
        assert str(error) == error.message

    def test_error_with_formatted_message(self):
        error = FTUtilityError(
            ErrorEnum.IMAGE_RESIZE_FAILED,
            details='invalid data',
        )
        assert error.error_code == 'FTIR006'
        assert error.message == 'Image resize failed: invalid data'
        assert error.additional_info == {'details': 'invalid data'}

    def test_invalid_dimensions_message(self):
        error = FTUtilityError(ErrorEnum.INVALID_DIMENSIONS, width='abc', height=1080)
        assert error.error_code == 'FTIR004'
        assert 'abc' in error.message
        assert '1080' in error.message
