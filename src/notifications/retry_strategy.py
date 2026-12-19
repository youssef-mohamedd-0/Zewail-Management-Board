class RetryStrategy:
    # Bonus 1D Strategy: controls how many retries happen after the first attempt.
    def __init__(self, max_retries=3):
        self.max_retries = max_retries

    def can_retry(self, retries_used):
        return retries_used < self.max_retries


def deliver_with_retry(send_func, strategy=None):
    # Try once, then retry up to max_retries times if an error happens.
    if strategy is None:
        strategy = RetryStrategy(max_retries=3)

    retries_used = 0
    while True:
        try:
            send_func()
            return {"ok": True, "retries_used": retries_used}
        except Exception as err:
            if not strategy.can_retry(retries_used):
                return {"ok": False, "retries_used": retries_used, "error": str(err)}
            retries_used += 1
