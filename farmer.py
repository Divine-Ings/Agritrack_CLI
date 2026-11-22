
class Farmer:
    """A farmer who brings grains to the cooperative."""

    def __init__(self, farmer_id, full_name, phone_number, village, is_active=True):
        self.farmer_id = farmer_id
        self.full_name = full_name
        self.phone_number = phone_number
        self.village = village
        self.is_active = is_active

    def code(self):
        return "FRM-" + str(self.farmer_id)

    @staticmethod
    def from_row(row):
        return Farmer(row[0], row[1], row[2], row[3], row[4])

    def save(self, db):
        """Insert the farmer, or update the row if we already have an id ."""
        if self.farmer_id is None:
            row = db.execute_return(
                """
                INSERT INTO farmers (full_name, phone_number, village)
                VALUES (%s, %s, %s)
                RETURNING farmer_id
                """,
                (self.full_name, self.phone_number, self.village),
            )
            self.farmer_id = row[0]
        else:
            db.execute(
                """
                UPDATE farmers
                SET full_name = %s, phone_number = %s, village = %s, is_active = %s
                WHERE farmer_id = %s
                """,
                (self.full_name, self.phone_number, self.village, self.is_active, self.farmer_id),
            )

    def remove(self, db):
        """Delete the farmer, or deactivate them when batches still point at them."""
        count = db.query_one(
            "SELECT COUNT(*) FROM crop_batches WHERE farmer_id = %s",
            (self.farmer_id,),
        )
        if count[0] > 0:
            self.is_active = False
            self.save(db)
            return "deactivated"
        db.execute("DELETE FROM farmers WHERE farmer_id = %s", (self.farmer_id,))
        return "deleted"

    @staticmethod
    def get_all(db, active_only=False):
        sql = "SELECT farmer_id, full_name, phone_number, village, is_active FROM farmers"
        if active_only:
            sql = sql + " WHERE is_active = TRUE"
        sql = sql + " ORDER BY full_name"
        rows = db.query(sql)
        farmers = []
        for row in rows:
            farmers.append(Farmer.from_row(row))
        return farmers

    @staticmethod
    def get_by_id(db, farmer_id):
        row = db.query_one(
            """
            SELECT farmer_id, full_name, phone_number, village, is_active
            FROM farmers
            WHERE farmer_id = %s
            """,
            (farmer_id,),
        )
        if row is None:
            return None
        return Farmer.from_row(row)
