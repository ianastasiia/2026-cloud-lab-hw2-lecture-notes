class PermanentJobError(Exception):
    """Ошибка задачи, при которой повтор не поможет."""
    pass


class RetryableJobError(Exception):
    """Временная ошибка, допускающая повторную попытку."""
    pass
