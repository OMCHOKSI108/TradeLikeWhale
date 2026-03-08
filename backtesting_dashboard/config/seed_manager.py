import numpy as np
from typing import Optional


class SeedManager:
    """Global seed manager for deterministic reproducibility."""
    def __init__(self, base_seed: int = 42):
        self.base_seed = base_seed
        self.sub_seed = 0

    def next_seed(self) -> int:
        """Generate next deterministic seed."""
        self.sub_seed += 1
        return self.base_seed + self.sub_seed

    def reset(self, base_seed: int = 42):
        """Reset seed manager."""
        self.base_seed = base_seed
        self.sub_seed = 0


# Global instance
seed_mgr = SeedManager()
