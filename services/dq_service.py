class DataQualityService:
    @staticmethod
    def validate_dataset(results: list):
        if not results:
            return True
        
        # Check for integrity gaps (e.g., critical fields missing)
        critical_fields = ["id", "user_id"]
        for row in results:
            if any(row.get(field) is None for field in critical_fields):
                return False # Found an orphan record
        return True