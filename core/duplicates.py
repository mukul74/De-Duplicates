from collections import defaultdict
from imagehash import ImageHash

class DuplicateFinder:
    """Group images by perceptual similarity."""
    
    @staticmethod
    def hamming_distance(hash1_str: str, hash2_str: str) -> int:
        """Distance between two pHash values."""
        if not hash1_str or not hash2_str:
            return 999
        try:
            h1 = ImageHash(bin(int(hash1_str, 16))[2:].zfill(64))
            h2 = ImageHash(bin(int(hash2_str, 16))[2:].zfill(64))
            return h1 - h2
        except:
            return 999
    
    @staticmethod
    def find_groups(analyses: list, threshold: int = 5) -> dict:
        """
        Cluster images by similarity.
        threshold=5: very similar (recommended for MVP)
        """
        groups = defaultdict(list)
        
        # Group by pHash distance
        for analysis in analyses:
            if not analysis or not analysis['phash']:
                continue
            
            matched = False
            for group_hash, members in groups.items():
                if DuplicateFinder.hamming_distance(analysis['phash'], group_hash) <= threshold:
                    members.append(analysis)
                    matched = True
                    break
            
            if not matched:
                groups[analysis['phash']].append(analysis)
        
        # Return only duplicates (groups with 2+ images)
        return {k: v for k, v in groups.items() if len(v) > 1}