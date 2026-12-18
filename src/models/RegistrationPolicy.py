class RegistrationPolicy:

    def __init__(self, min_credits=12, max_credits=18):
        self.min_credits = min_credits
        self.max_credits = max_credits

    def validate_credits(self, total_credits):

        if total_credits < self.min_credits:

            missing = self.min_credits - total_credits

            return False, (
                f"Total credits ({total_credits}) are below "
                f"the minimum ({self.min_credits}). "
                f"Add at least {missing} credit hour(s)."
            )

        if total_credits > self.max_credits:

            excess = total_credits - self.max_credits

            return False, (
                f"Total credits ({total_credits}) exceed "
                f"the maximum ({self.max_credits}). "
                f"Remove at least {excess} credit hour(s)."
            )

        return True, "Credit hours within policy limits"
