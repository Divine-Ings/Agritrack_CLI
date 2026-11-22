# Owner: Regis Ndizihiwe (@rrexxxxxxxxx)
# CropPrice is the admin base price. PriceQuote does the fair-price math.


class CropPrice:
    """Base cost per kilogram for one crop. Only an admin should save this."""

    def __init__(self, crop_name, base_cost):
        self.crop_name = crop_name
        self.base_cost = float(base_cost)

    def save(self, db, user_id):
        db.execute(
            """
            INSERT INTO crop_prices (crop_name, base_cost_rwf, updated_by)
            VALUES (%s, %s, %s)
            ON CONFLICT (crop_name) DO UPDATE
            SET base_cost_rwf = EXCLUDED.base_cost_rwf,
                updated_by = EXCLUDED.updated_by
            """,
            (self.crop_name, self.base_cost, user_id),
        )

    def delete(self, db):
        count = db.query_one(
            "SELECT COUNT(*) FROM crop_batches WHERE crop_name = %s",
            (self.crop_name,),
        )
        if count[0] > 0:
            print(self.crop_name + " still has stored batches, so its base price cannot be removed.")
            return False
        db.execute("DELETE FROM crop_prices WHERE crop_name = %s", (self.crop_name,))
        return True

    @staticmethod
    def get(db, crop_name):
        row = db.query_one(
            "SELECT crop_name, base_cost_rwf FROM crop_prices WHERE crop_name = %s",
            (crop_name,),
        )
        if row is None:
            return None
        return CropPrice(row[0], row[1])

    @staticmethod
    def get_all(db):
        rows = db.query("SELECT crop_name, base_cost_rwf FROM crop_prices ORDER BY crop_name")
        prices = []
        for row in rows:
            prices.append(CropPrice(row[0], row[1]))
        return prices


class PriceQuote:
    """A fair selling price for one batch.

    fair price per kg = (base cost + transport per kg) x (1 + margin / 100)
    total value = fair price per kg x weight
    """

    def __init__(self, base_cost, transport_cost, margin_percent, weight_kg):
        self.quote_id = None
        self.batch_id = None
        self.farmer_name = ""
        self.crop_name = ""
        self.base_cost = float(base_cost)
        self.transport_cost = float(transport_cost)
        self.margin_percent = float(margin_percent)
        self.weight_kg = float(weight_kg)
        self.fair_price = 0
        self.total_value = 0
        self.quoted_at = None

    def code(self):
        return "QTE-" + str(self.quote_id)

    def batch_code(self):
        return "BTH-" + str(self.batch_id)

    def calculate(self):
        """Work out the fair price and store it on this object."""
        multiplier = 1 + (self.margin_percent / 100)
        self.fair_price = (self.base_cost + self.transport_cost) * multiplier
        self.fair_price = round(self.fair_price, 2)
        self.total_value = round(self.fair_price * self.weight_kg, 2)
        return self.fair_price, self.total_value

    def save(self, db, batch_id, user_id):
        """Calculate, then insert the quote so it stays after the program closes."""
        self.batch_id = batch_id
        self.calculate()
        row = db.execute_return(
            """
            INSERT INTO price_quotes (
                batch_id, base_cost_rwf, transport_cost_rwf, margin_percent,
                fair_price_per_kg, total_value_rwf, quoted_by
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING quote_id
            """,
            (
                self.batch_id,
                self.base_cost,
                self.transport_cost,
                self.margin_percent,
                self.fair_price,
                self.total_value,
                user_id,
            ),
        )
        self.quote_id = row[0]

    def delete(self, db):
        db.execute("DELETE FROM price_quotes WHERE quote_id = %s", (self.quote_id,))

    @staticmethod
    def from_row(row):
        quote = PriceQuote(row[5], row[6], row[7], row[4])
        quote.quote_id = row[0]
        quote.batch_id = row[1]
        quote.farmer_name = row[2]
        quote.crop_name = row[3]
        quote.fair_price = float(row[8])
        quote.total_value = float(row[9])
        quote.quoted_at = row[10]
        return quote

    @staticmethod
    def get_all(db):
        rows = db.query(
            """
            SELECT
                q.quote_id,
                q.batch_id,
                f.full_name,
                b.crop_name,
                b.weight_kg,
                q.base_cost_rwf,
                q.transport_cost_rwf,
                q.margin_percent,
                q.fair_price_per_kg,
                q.total_value_rwf,
                q.quoted_at
            FROM price_quotes AS q
            JOIN crop_batches AS b ON b.batch_id = q.batch_id
            JOIN farmers AS f ON f.farmer_id = b.farmer_id
            ORDER BY q.quote_id DESC
            """
        )
        quotes = []
        for row in rows:
            quotes.append(PriceQuote.from_row(row))
        return quotes

    @staticmethod
    def get_by_id(db, quote_id):
        rows = PriceQuote.get_all(db)
        for quote in rows:
            if quote.quote_id == quote_id:
                return quote
        return None
