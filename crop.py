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

    def save(self, db, user_id):
        """Insert a new delivery and keep the new id on this object."""
        row = db.execute_return(
            """
            INSERT INTO crop_batches (
                farmer_id, crop_name, weight_kg, storage_bin,
                shelf_life_days, received_on, recorded_by
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING batch_id
            """,
            (
                self.farmer_id,
                self.crop_name,
                self.weight_kg,
                self.storage_bin,
                self.shelf_life_days,
                self.received_on,
                user_id,
            ),
        )
        self.batch_id = row[0]

    def update_weight(self, db, weight_kg):
        self.weight_kg = float(weight_kg)
        db.execute(
            "UPDATE crop_batches SET weight_kg = %s WHERE batch_id = %s",
            (self.weight_kg, self.batch_id),
        )

    def update_bin(self, db, storage_bin):
        self.storage_bin = storage_bin
        db.execute(
            "UPDATE crop_batches SET storage_bin = %s WHERE batch_id = %s",
            (self.storage_bin, self.batch_id),
        )

    def update_shelf_life(self, db, shelf_life_days):
        self.shelf_life_days = shelf_life_days
        db.execute(
            "UPDATE crop_batches SET shelf_life_days = %s WHERE batch_id = %s",
            (self.shelf_life_days, self.batch_id),
        )

    def update_status(self, db, status):
        self.status = status
        db.execute(
            "UPDATE crop_batches SET status = %s WHERE batch_id = %s",
            (self.status, self.batch_id),
        )

    def update_received(self, db, received_on):
        self.received_on = received_on
        db.execute(
            "UPDATE crop_batches SET received_on = %s WHERE batch_id = %s",
            (self.received_on, self.batch_id),
        )

    def delete(self, db):
        db.execute("DELETE FROM crop_batches WHERE batch_id = %s", (self.batch_id,))

    @staticmethod
    def get_by_id(db, batch_id):
        row = db.query_one(BATCH_SQL + " WHERE b.batch_id = %s", (batch_id,))
        if row is None:
            return None
        return CropBatch.from_row(row)

    @staticmethod
    def get_in_storage(db):
        sql = BATCH_SQL + """
            WHERE b.status = 'in_storage'
            ORDER BY (b.shelf_life_days - (CURRENT_DATE - b.received_on)), b.batch_id
        """
        return CropBatch.rows_to_batches(db.query(sql))

    @staticmethod
    def get_all(db):
        sql = BATCH_SQL + """
            ORDER BY (b.shelf_life_days - (CURRENT_DATE - b.received_on)), b.batch_id
        """
        return CropBatch.rows_to_batches(db.query(sql))

    @staticmethod
    def search(db, kind, text):
        pattern = "%" + text + "%"
        if kind == "farmer":
            sql = BATCH_SQL + " WHERE f.full_name ILIKE %s"
        else:
            sql = BATCH_SQL + " WHERE b.crop_name ILIKE %s"
        sql = sql + " ORDER BY (b.shelf_life_days - (CURRENT_DATE - b.received_on)), b.batch_id"
        return CropBatch.rows_to_batches(db.query(sql, (pattern,)))
    