from tqdm import tqdm
from typing import Dict

class ProgressTracker:
    """Tracks progress of operations with success/failure counts"""

    def __init__(self, total: int, desc: str):
        self.pbar = tqdm(total=total, desc=desc, unit="item")
        self.successful = 0
        self.failed = 0

    def update(self, success: bool = True, postfix: Dict = None):
        """Update progress"""
        if success:
            self.successful += 1
        else:
            self.failed += 1
        self.pbar.update(1)
        if postfix:
            self.pbar.set_postfix(postfix)

    def close(self):
        """Close progress bar and print summary"""
        self.pbar.close()
        print(f"\n{'='*50}")
        print(f"Operation Summary:")
        print(f"Successful: {self.successful}")
        print(f"Failed: {self.failed}")
        print(f"Total: {self.successful + self.failed}")
        print(f"{'='*50}")