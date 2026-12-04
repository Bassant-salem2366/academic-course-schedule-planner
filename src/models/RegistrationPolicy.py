class RegistrationPolicy:
    def __init__(self,min_credits=0,max_credits=18):
        self.min_credits=min_credits
        self.max_credits=max_credits

    def validate_credits(self,total_credits):
        if total_credits>self.max_credits:
            return False,f"Total credits({total_credits})exceed maximum allowed({self.max_credits})"
        if total_credits<self.min_credits:
            return False,f"Total credits({total_credits})are below minimum required({self.min_credits})"
        return True,"Credit hours within policy limits"