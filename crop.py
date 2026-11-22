BATCH_SQL = """
    SELECT
        b.batch_id,
        b.farmer_id,
        f.full_name,
        b.crop_name,
        b.weight_kg,
        b.storage_bin,
        b.shelf_life_days,
        b.received_on,
        (b.shelf_life_days - (CURRENT_DATE - b.received_on)),
        b.status,
        COALESCE(u.full_name, 'Unknown')
    FROM crop_batches AS b
    JOIN farmers AS f ON f.farmer_id = b.farmer_id
    LEFT JOIN users AS u ON u.user_id = b.recorded_by
"""
class CropBatch:
    """One stored delivery of grain."""

    def __init__(
        self,
        batch_id,
        farmer_id,
        farmer_name,
        crop_name,
        weight_kg,
        storage_bin,
        shelf_life_days,
        received_on,
        days_left,
        status,
        recorded_by_name,
    ):
        self.batch_id = batch_id
        self.farmer_id = farmer_id
        self.farmer_name = farmer_name
        self.crop_name = crop_name
        self.weight_kg = float(weight_kg)
        self.storage_bin = storage_bin
        self.shelf_life_days = shelf_life_days
        self.received_on = received_on
        self.days_left = int(days_left)
        self.status = status
        self.recorded_by_name = recorded_by_name

    def code(self):
        return "BTH-" + str(self.batch_id)

    def label(self):
        """5 days or fewer is a warning. A negative number means it already expired."""
        if self.days_left < 0:
            return "EXPIRED"
        if self.days_left <= 5:
            return "WARNING: EXPIRING"
        return "OK"

    @staticmethod
    def from_row(row):
        return CropBatch(
            row[0],
            row[1],
            row[2],
            row[3],
            row[4],
            row[5],
            row[6],
            row[7],
            row[8],
            row[9],
            row[10],
        )

    @staticmethod
    def rows_to_batches(rows):
        batches = []
        for row in rows:
            batches.append(CropBatch.from_row(row))
        return batches