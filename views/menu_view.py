
from datetime import date, datetime


class MenuView:
    """What the clerk and the admin see on the screen."""

    def show_banner(self):
        line = "=" * 54
        print(line)
        print("WELCOME TO AGRITRACK CLI (v1.0)".center(54))
        print("Grain stock, expiry warnings, and fair prices".center(54))
        print(line)

    def pause(self):
        input("Press Enter to return to the menu...")

    def ask_text(self, label):
        while True:
            text = input(label + ": ").strip()
            if text != "":
                return text
            print("This cannot be left blank.")

    def ask_int(self, label, lowest, highest):
        while True:
            text = input(label + ": ").strip()
            try:
                number = int(text)
            except ValueError:
                print("Please type a whole number.")
                continue
            if number < lowest or number > highest:
                print("Please type a number from " + str(lowest) + " to " + str(highest) + ".")
                continue
            return number

    def ask_float(self, label, lowest, highest):
        while True:
            text = input(label + ": ").strip()
            try:
                number = float(text)
            except ValueError:
                print("Please type a number.")
                continue
            if number < lowest or number > highest:
                print("Please type a number from " + str(lowest) + " to " + str(highest) + ".")
                continue
            return number

    def ask_code(self, label, prefix):
        """Accept 1 or BTH-1. Keep asking until the number is valid."""
        while True:
            text = input(label + ": ").strip().upper()
            if text.startswith(prefix + "-"):
                text = text[len(prefix) + 1 :]
            try:
                number = int(text)
            except ValueError:
                print("Type a number like 1 or " + prefix + "-1.")
                continue
            if number < 1:
                print("Type a number like 1 or " + prefix + "-1.")
                continue
            return number

    def ask_date(self, label):
        """Blank means today."""
        while True:
            text = input(label + " (YYYY-MM-DD, or Enter for today): ").strip()
            if text == "":
                return date.today()
            try:
                return datetime.strptime(text, "%Y-%m-%d").date()
            except ValueError:
                print("Date must look like 2026-11-22.")

    def ask_choice(self, label="Type a number and press Enter"):
        return input(label + ": ").strip()

    def show_message(self, text):
        print(text)

    def show_blank_line(self):
        print("")

    def show_section(self, title):
        print("")
        print("--- " + title + " ---")

    def show_login_help(self):
        print("")
        print("Sign in. Type 0 as the username to exit.")
        print("Demo usernames: admin (manager) and clerk (storekeeper).")
        print("Passwords are in README.md.")

    def show_home_menu(self, user):
        print("")
        print("Signed in as " + user.full_name + " (" + user.role + ").")
        if user.is_admin():
            print("Admin access includes staff accounts and crop base prices.")
        else:
            print("Storekeeper access includes stock, farmers, search, and fair prices.")
        print("What would you like to do today?")
        print("  1. Record New Crop Delivery")
        print("  2. View All Stored Crops and Expiry Warnings")
        print("  3. Calculate Recommended Selling Price")
        print("  4. Search Records by Farmer or Crop")
        print("  5. Manage Farmers")
        print("  6. Update or Remove a Stored Batch")
        print("  7. View or Remove Price Quotes")
        if user.is_admin():
            print("  8. Manage Staff Accounts")
            print("  9. Set Crop Base Prices")
        print("  0. Log out")
        print("  E. Exit program")

    def show_farmers(self, farmers):
        if len(farmers) == 0:
            print("No farmers to show.")
            return
        print("Code    Name             Phone            Village     Active")
        print("-" * 68)
        for farmer in farmers:
            active = "yes" if farmer.is_active else "no"
            print(
                f"{farmer.code():7} {farmer.full_name:16} {farmer.phone_number:16} "
                f"{farmer.village:11} {active}"
            )

    def show_batches(self, batches):
        if len(batches) == 0:
            print("No batches to show.")
            return
        print("Code   Farmer           Crop    Kg      Bin     Received    Days  Flag")
        print("-" * 86)
        for batch in batches:
            print(
                f"{batch.code():6} {batch.farmer_name:16} {batch.crop_name:7} "
                f"{batch.weight_kg:7.2f} {batch.storage_bin:7} {str(batch.received_on):11} "
                f"{batch.days_left:5} {batch.label()}"
            )
        print("EXPIRED means the shelf life has passed. WARNING: EXPIRING means 5 days or fewer remain.")

    def show_one_batch(self, batch):
        print("Batch: " + batch.code())
        print("Farmer: FRM-" + str(batch.farmer_id) + " " + batch.farmer_name)
        print("Crop: " + batch.crop_name)
        print("Weight: " + f"{batch.weight_kg:.2f}" + " kg")
        print("Bin: " + batch.storage_bin)
        print("Received: " + str(batch.received_on))
        print("Shelf life: " + str(batch.shelf_life_days) + " days")
        print("Days left: " + str(batch.days_left))
        print("Status: " + batch.status)
        print("Flag: " + batch.label())
        print("Recorded by: " + batch.recorded_by_name)

    def show_prices(self, prices):
        if len(prices) == 0:
            print("No crop prices yet.")
            return
        for price in prices:
            print("  " + price.crop_name + "  " + f"{price.base_cost:,.2f} RWF/kg")

    def show_quote_result(self, quote):
        print("")
        print("Base cost: " + f"{quote.base_cost:,.2f} RWF/kg")
        print("Transport: " + f"{quote.transport_cost:,.2f} RWF/kg")
        print("Margin: " + str(quote.margin_percent) + "%")
        print("Fair price: " + f"{quote.fair_price:,.2f} RWF/kg")
        print("Total value: " + f"{quote.total_value:,.2f} RWF")
        print("SUCCESS: Quote " + quote.code() + " saved.")

    def show_quotes(self, quotes):
        if len(quotes) == 0:
            print("No price quotes yet.")
            return
        print("Code   Batch  Farmer           Crop    Fair price       Total")
        print("-" * 72)
        for quote in quotes:
            print(
                f"{quote.code():6} {quote.batch_code():6} {quote.farmer_name:16} "
                f"{quote.crop_name:7} {quote.fair_price:10,.2f} RWF/kg  {quote.total_value:12,.2f} RWF"
            )

    def show_staff(self, users):
        print("ID  Username   Name                 Role          Active")
        print("-" * 62)
        for person in users:
            active = "yes" if person.is_active else "no"
            print(
                f"{person.user_id:<3} {person.username:10} {person.full_name:20} "
                f"{person.role:13} {active}"
            )
