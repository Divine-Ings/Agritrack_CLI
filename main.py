from datetime import date, datetime

import psycopg2

from crop import CropBatch
from database import Database
from farmer import Farmer
from price import CropPrice, PriceQuote
from user import User


def ask_text(label):
    while True:
        text = input(label + ": ").strip()
        if text != "":
            return text
        print("This cannot be left blank.")


def ask_int(label, lowest, highest):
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


def ask_float(label, lowest, highest):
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


def ask_code(label, prefix):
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


def ask_date(label):
    """Blank means today."""
    while True:
        text = input(label + " (YYYY-MM-DD, or Enter for today): ").strip()
        if text == "":
            return date.today()
        try:
            return datetime.strptime(text, "%Y-%m-%d").date()
        except ValueError:
            print("Date must look like 2026-11-22.")


def pause():
    input("Press Enter to return to the menu...")


def show_banner():
    line = "=" * 54
    print(line)
    print("WELCOME TO AGRITRACK CLI (v1.0)".center(54))
    print("Grain stock, expiry warnings, and fair prices".center(54))
    print(line)


class AgriTrackApp:
    """The program the clerk and the admin actually use."""

    def __init__(self):
        self.db = Database()
        self.user = None
        self.running = True

    def start(self):
        show_banner()
        self.db.connect()
        self.db.create_tables()
        self.db.seed()
        print("Database ready.")
        while self.running:
            self.user = self.login_screen()
            if self.user is None:
                break
            self.home_menu()
        print("Goodbye.")

    def login_screen(self):
        print("")
        print("Sign in. Type 0 as the username to exit.")
        print("Demo usernames: admin (manager) and clerk (storekeeper).")
        print("Passwords are in README.md.")
        while True:
            username = ask_text("Username")
            if username == "0":
                return None
            password = ask_text("Password")
            user = User.login(self.db, username, password)
            if user is None:
                print("")
                continue
            print("Signed in as " + user.full_name + " (" + user.role + ").")
            return user

    def chose_exit(self, choice):
        """E or exit closes the whole program from any menu."""
        if choice.lower() in ["e", "exit"]:
            self.running = False
            return True
        return False

    def home_menu(self):
        while self.running:
            print("")
            print("Signed in as " + self.user.full_name + " (" + self.user.role + ").")
            if self.user.is_admin():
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
            if self.user.is_admin():
                print("  8. Manage Staff Accounts")
                print("  9. Set Crop Base Prices")
            print("  0. Log out")
            print("  E. Exit program")
            choice = input("Type a number and press Enter: ").strip().lower()
            if choice == "0":
                print("Logged out.")
                return
            if self.chose_exit(choice):
                return
            try:
                self.open_choice(choice)
            except psycopg2.Error as error:
                print("")
                print("Not saved. " + self.friendly_error(error))
                pause()
            if not self.running:
                return

    def open_choice(self, choice):
        if choice == "1":
            self.record_delivery()
        elif choice == "2":
            self.view_stock()
        elif choice == "3":
            self.calculate_price()
        elif choice == "4":
            self.search_stock()
        elif choice == "5":
            self.farmer_menu()
        elif choice == "6":
            self.batch_menu()
        elif choice == "7":
            self.quote_menu()
        elif choice == "8" and self.user.is_admin():
            self.staff_menu()
        elif choice == "9" and self.user.is_admin():
            self.base_price_menu()
        elif choice in ["8", "9"]:
            print("Only an admin can do that.")
        else:
            print("That is not one of the menu numbers. Try again.")

    def friendly_error(self, error):
        text = str(error).lower()
        if "phone" in text:
            return "That phone number is already registered."
        if "username" in text:
            return "That username is already taken."
        if "crop_batches_crop_name_fkey" in text or "crop_prices" in text:
            return "That crop has no base price yet. An admin must add it first."
        return "The database did not accept that change."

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

    def record_delivery(self):
        print("")
        print("--- Record New Crop Delivery ---")
        farmers = Farmer.get_all(self.db, active_only=True)
        prices = CropPrice.get_all(self.db)
        if len(farmers) == 0:
            print("No farmers yet. Register a farmer first.")
            pause()
            return
        if len(prices) == 0:
            print("No crop prices yet. Ask an admin to set a base price first.")
            pause()
            return
        print("Active farmers:")
        self.show_farmers(farmers)
        farmer_id = ask_code("Farmer code", "FRM")
        farmer = Farmer.get_by_id(self.db, farmer_id)
        if farmer is None or farmer.is_active is not True:
            print("Choose an active farmer.")
            pause()
            return
        print("Crops with a base price:")
        for price in prices:
            print("  " + price.crop_name + "  " + f"{price.base_cost:,.2f} RWF/kg")
        crop_name = ask_text("Crop name").title()
        if CropPrice.get(self.db, crop_name) is None:
            print("That crop has no base price. An admin must add it first.")
            pause()
            return
        weight = ask_float("Weight in kg", 0.01, 1000000)
        storage_bin = ask_text("Storage bin (example Bin-A1)")
        shelf_life = ask_int("Shelf life in days", 1, 3650)
        received = ask_date("Received date")
        if received > date.today():
            print("Received date cannot be in the future.")
            pause()
            return
        batch = CropBatch(
            None,
            farmer.farmer_id,
            farmer.full_name,
            crop_name,
            weight,
            storage_bin,
            shelf_life,
            received,
            0,
            "in_storage",
            self.user.full_name,
        )
        batch.save(self.db, self.user.user_id)
        saved = CropBatch.get_by_id(self.db, batch.batch_id)
        print("")
        print("SUCCESS: Crop batch " + saved.code() + " saved to " + saved.storage_bin + "!")
        print("Days left: " + str(saved.days_left) + " [" + saved.label() + "]")
        pause()

    def view_stock(self):
        print("")
        print("--- Stored Crops and Expiry Warnings ---")
        print("Which batches should I show?")
        print("  1. Crops still in storage")
        print("  2. Every batch, including sold and spoiled")
        print("  0. Back")
        print("  E. Exit program")
        choice = input("Type a number and press Enter: ").strip()
        if choice == "0" or self.chose_exit(choice):
            return
        if choice == "2":
            batches = CropBatch.get_all(self.db)
        elif choice == "1":
            batches = CropBatch.get_in_storage(self.db)
        else:
            print("That is not one of the menu numbers. Try again.")
            return
        self.show_batches(batches)
        pause()

    def calculate_price(self):
        print("")
        print("--- Calculate Recommended Selling Price ---")
        batch_id = ask_code("Batch code", "BTH")
        batch = CropBatch.get_by_id(self.db, batch_id)
        if batch is None:
            print("No batch with that code.")
            pause()
            return
        if batch.status != "in_storage":
            print("Only batches still in storage can be priced.")
            pause()
            return
        crop_price = CropPrice.get(self.db, batch.crop_name)
        if crop_price is None:
            print("That crop has no base price. An admin must set one first.")
            pause()
            return
        self.show_one_batch(batch)
        print("Formula: (base cost + transport per kg) x (1 + margin / 100)")
        transport = ask_float("Transport cost per kg in RWF", 0, 10000000)
        margin = ask_float("Profit margin percent", 0, 100)
        quote = PriceQuote(crop_price.base_cost, transport, margin, batch.weight_kg)
        quote.calculate()
        quote.save(self.db, batch.batch_id, self.user.user_id)
        print("")
        print("Base cost: " + f"{quote.base_cost:,.2f} RWF/kg")
        print("Transport: " + f"{quote.transport_cost:,.2f} RWF/kg")
        print("Margin: " + str(quote.margin_percent) + "%")
        print("Fair price: " + f"{quote.fair_price:,.2f} RWF/kg")
        print("Total value: " + f"{quote.total_value:,.2f} RWF")
        print("SUCCESS: Quote " + quote.code() + " saved.")
        pause()

    def search_stock(self):
        print("")
        print("--- Search Records ---")
        print("Search by")
        print("  1. Farmer name")
        print("  2. Crop name")
        print("  0. Back")
        print("  E. Exit program")
        choice = input("Type a number and press Enter: ").strip()
        if choice == "0" or self.chose_exit(choice):
            return
        if choice == "1":
            kind = "farmer"
        elif choice == "2":
            kind = "crop"
        else:
            print("That is not one of the menu numbers. Try again.")
            return
        text = ask_text("Search text")
        if len(text) < 2:
            print("Type at least 2 characters to search.")
            pause()
            return
        batches = CropBatch.search(self.db, kind, text)
        if len(batches) == 0:
            print("No results found.")
        else:
            self.show_batches(batches)
        pause()

    def farmer_menu(self):
        while self.running:
            print("")
            print("Manage farmers")
            print("  1. Register a farmer")
            print("  2. List active farmers")
            print("  3. List every farmer")
            print("  4. Update a farmer")
            print("  5. Remove or deactivate a farmer")
            print("  0. Back")
            print("  E. Exit program")
            choice = input("Type a number and press Enter: ").strip()
            if choice == "0" or self.chose_exit(choice):
                return
            if choice == "1":
                self.register_farmer()
            elif choice == "2":
                self.show_farmers(Farmer.get_all(self.db, active_only=True))
                pause()
            elif choice == "3":
                self.show_farmers(Farmer.get_all(self.db))
                pause()
            elif choice == "4":
                self.update_farmer()
            elif choice == "5":
                self.remove_farmer()
            else:
                print("That is not one of the menu numbers. Try again.")

    def register_farmer(self):
        print("")
        print("--- Register a farmer ---")
        full_name = ask_text("Farmer name")
        phone = ask_text("Phone number").replace(" ", "")
        village = ask_text("Village")
        farmer = Farmer(None, full_name, phone, village, True)
        farmer.save(self.db)
        print("")
        print("SUCCESS: " + farmer.code() + " " + farmer.full_name + " saved.")
        pause()

    def update_farmer(self):
        print("")
        print("--- Update a farmer ---")
        farmer = Farmer.get_by_id(self.db, ask_code("Farmer code", "FRM"))
        if farmer is None:
            print("No farmer with that code.")
            pause()
            return
        state = "active" if farmer.is_active else "inactive"
        print(farmer.code() + " " + farmer.full_name + " | " + farmer.phone_number + " | " + farmer.village + " | " + state)
        print("What should change?")
        print("  1. Name")
        print("  2. Phone")
        print("  3. Village")
        print("  4. Activate or deactivate")
        print("  0. Back")
        choice = input("Type a number and press Enter: ").strip()
        if choice == "0":
            return
        if choice == "1":
            farmer.full_name = ask_text("New name")
        elif choice == "2":
            farmer.phone_number = ask_text("New phone").replace(" ", "")
        elif choice == "3":
            farmer.village = ask_text("New village")
        elif choice == "4":
            answer = ask_text("Active (yes or no)").lower()
            if answer not in ["yes", "no"]:
                print("Type yes or no.")
                pause()
                return
            farmer.is_active = answer == "yes"
        else:
            print("That is not one of the menu numbers. Try again.")
            return
        farmer.save(self.db)
        print("SUCCESS: " + farmer.code() + " updated.")
        pause()

    def remove_farmer(self):
        print("")
        print("--- Remove a farmer ---")
        farmer = Farmer.get_by_id(self.db, ask_code("Farmer code", "FRM"))
        if farmer is None:
            print("No farmer with that code.")
            pause()
            return
        print("You chose " + farmer.code() + " " + farmer.full_name + ".")
        typed = ask_text("Type DELETE to confirm")
        if typed.upper() != "DELETE":
            print("Cancelled.")
            pause()
            return
        result = farmer.remove(self.db)
        if result == "deleted":
            print("SUCCESS: " + farmer.code() + " deleted.")
        else:
            print(farmer.code() + " has deliveries, so the profile was deactivated instead of deleted.")
        pause()

    def batch_menu(self):
        while self.running:
            print("")
            print("Update or remove a stored batch")
            print("  1. Update a batch")
            print("  2. Remove a batch")
            print("  0. Back")
            print("  E. Exit program")
            choice = input("Type a number and press Enter: ").strip()
            if choice == "0" or self.chose_exit(choice):
                return
            if choice == "1":
                self.update_batch()
            elif choice == "2":
                self.remove_batch()
            else:
                print("That is not one of the menu numbers. Try again.")

    def update_batch(self):
        print("")
        print("--- Update a batch ---")
        batch = CropBatch.get_by_id(self.db, ask_code("Batch code", "BTH"))
        if batch is None:
            print("No batch with that code.")
            pause()
            return
        self.show_one_batch(batch)
        print("What should change?")
        print("  1. Weight")
        print("  2. Storage bin")
        print("  3. Shelf life")
        print("  4. Status")
        print("  5. Received date")
        print("  0. Back")
        choice = input("Type a number and press Enter: ").strip()
        if choice == "0":
            return
        if choice == "1":
            batch.update_weight(self.db, ask_float("New weight in kg", 0.01, 1000000))
        elif choice == "2":
            batch.update_bin(self.db, ask_text("New storage bin"))
        elif choice == "3":
            batch.update_shelf_life(self.db, ask_int("New shelf life in days", 1, 3650))
        elif choice == "4":
            status = ask_text("Status (in_storage, sold, or spoiled)").lower()
            if status not in ["in_storage", "sold", "spoiled"]:
                print("Status must be in_storage, sold, or spoiled.")
                pause()
                return
            batch.update_status(self.db, status)
        elif choice == "5":
            received = ask_date("Received date")
            if received > date.today():
                print("Received date cannot be in the future.")
                pause()
                return
            batch.update_received(self.db, received)
        else:
            print("That is not one of the menu numbers. Try again.")
            return
        updated = CropBatch.get_by_id(self.db, batch.batch_id)
        print("SUCCESS: " + updated.code() + " updated. Flag: " + updated.label())
        pause()

    def remove_batch(self):
        print("")
        print("--- Remove a batch ---")
        print("Removing a batch also removes its saved price quotes.")
        batch = CropBatch.get_by_id(self.db, ask_code("Batch code", "BTH"))
        if batch is None:
            print("No batch with that code.")
            pause()
            return
        self.show_one_batch(batch)
        typed = ask_text("Type DELETE to confirm")
        if typed.upper() != "DELETE":
            print("Cancelled.")
            pause()
            return
        code = batch.code()
        batch.delete(self.db)
        print("SUCCESS: " + code + " removed.")
        pause()

    def quote_menu(self):
        print("")
        print("--- Price Quotes ---")
        quotes = PriceQuote.get_all(self.db)
        if len(quotes) == 0:
            print("No price quotes yet.")
        else:
            print("Code   Batch  Farmer           Crop    Fair price       Total")
            print("-" * 72)
            for quote in quotes:
                print(
                    f"{quote.code():6} {quote.batch_code():6} {quote.farmer_name:16} "
                    f"{quote.crop_name:7} {quote.fair_price:10,.2f} RWF/kg  {quote.total_value:12,.2f} RWF"
                )
        print("  1. Remove a quote")
        print("  0. Back")
        print("  E. Exit program")
        choice = input("Type a number and press Enter: ").strip()
        if self.chose_exit(choice):
            return
        if choice != "1":
            return
        quote = PriceQuote.get_by_id(self.db, ask_code("Quote code", "QTE"))
        if quote is None:
            print("No quote with that code.")
            pause()
            return
        typed = ask_text("Type DELETE to confirm")
        if typed.upper() != "DELETE":
            print("Cancelled.")
            pause()
            return
        quote.delete(self.db)
        print("SUCCESS: Quote removed.")
        pause()

    def staff_menu(self):
        if not self.user.is_admin():
            print("Only an admin can do that.")
            return
        while self.running:
            print("")
            print("Manage staff accounts")
            print("  1. List staff")
            print("  2. Add a staff account")
            print("  3. Update a staff account")
            print("  0. Back")
            print("  E. Exit program")
            choice = input("Type a number and press Enter: ").strip()
            if choice == "0" or self.chose_exit(choice):
                return
            if choice == "1":
                self.list_staff()
            elif choice == "2":
                self.add_staff()
            elif choice == "3":
                self.update_staff()
            else:
                print("That is not one of the menu numbers. Try again.")

    def list_staff(self):
        print("")
        print("--- Staff accounts ---")
        print("ID  Username   Name                 Role          Active")
        print("-" * 62)
        for person in User.get_all(self.db):
            active = "yes" if person.is_active else "no"
            print(
                f"{person.user_id:<3} {person.username:10} {person.full_name:20} "
                f"{person.role:13} {active}"
            )
        pause()

    def add_staff(self):
        print("")
        print("--- Add a staff account ---")
        username = ask_text("Username")
        full_name = ask_text("Full name")
        role = ask_text("Role (admin or storekeeper)").lower()
        password = ask_text("Temporary password (at least 6 characters)")
        again = ask_text("Type the password again")
        if password != again:
            print("Those passwords did not match.")
            pause()
            return
        person = User(None, username, full_name, role, True)
        if person.save_new(self.db, password):
            print("")
            print("SUCCESS: Account " + person.username + " saved as " + person.role + ".")
        pause()

    def update_staff(self):
        print("")
        print("--- Update a staff account ---")
        person = User.get_by_id(self.db, ask_int("User ID", 1, 1000000))
        if person is None:
            print("That staff account does not exist.")
            pause()
            return
        print("What should change?")
        print("  1. Full name")
        print("  2. Password")
        print("  3. Activate or deactivate")
        print("  0. Back")
        choice = input("Type a number and press Enter: ").strip()
        if choice == "1":
            person.change_name(self.db, ask_text("New full name"))
            print("SUCCESS: " + person.username + " updated.")
        elif choice == "2":
            password = ask_text("New password (at least 6 characters)")
            again = ask_text("Type the password again")
            if password != again:
                print("Those passwords did not match.")
                pause()
                return
            if person.change_password(self.db, password):
                print("SUCCESS: Password updated for " + person.username + ".")
        elif choice == "3":
            answer = ask_text("Active (yes or no)").lower()
            if answer not in ["yes", "no"]:
                print("Type yes or no.")
                pause()
                return
            if person.set_active(self.db, answer == "yes", self.user):
                state = "active" if person.is_active else "inactive"
                print("SUCCESS: " + person.username + " is now " + state + ".")
        elif choice == "0":
            return
        else:
            print("That is not one of the menu numbers. Try again.")
            return
        pause()

    def base_price_menu(self):
        if not self.user.is_admin():
            print("Only an admin can do that.")
            return
        while self.running:
            print("")
            print("Set crop base prices")
            print("  1. List prices")
            print("  2. Add or update a price")
            print("  3. Remove a crop price")
            print("  0. Back")
            print("  E. Exit program")
            choice = input("Type a number and press Enter: ").strip()
            if choice == "0" or self.chose_exit(choice):
                return
            if choice == "1":
                self.list_prices()
            elif choice == "2":
                self.set_price()
            elif choice == "3":
                self.remove_price()
            else:
                print("That is not one of the menu numbers. Try again.")

    def list_prices(self):
        print("")
        print("--- Crop base prices ---")
        prices = CropPrice.get_all(self.db)
        if len(prices) == 0:
            print("No crop prices yet.")
        else:
            for price in prices:
                print(price.crop_name + "  " + f"{price.base_cost:,.2f} RWF/kg")
        pause()

    def set_price(self):
        print("")
        print("--- Add or update a crop price ---")
        crop_name = ask_text("Crop name").title()
        amount = ask_float("Base cost per kg in RWF", 0, 10000000)
        price = CropPrice(crop_name, amount)
        price.save(self.db, self.user.user_id)
        print("")
        print("SUCCESS: " + price.crop_name + " base price is " + f"{price.base_cost:,.2f} RWF/kg.")
        pause()

    def remove_price(self):
        print("")
        print("--- Remove a crop price ---")
        crop_name = ask_text("Crop name").title()
        price = CropPrice.get(self.db, crop_name)
        if price is None:
            print("That crop price does not exist.")
            pause()
            return
        typed = ask_text("Type DELETE to confirm")
        if typed.upper() != "DELETE":
            print("Cancelled.")
            pause()
            return
        if price.delete(self.db):
            print("SUCCESS: Crop price removed.")
        pause()


if __name__ == "__main__":
    app = AgriTrackApp()
    try:
        app.start()
    except KeyboardInterrupt:
        print("")
        print("Closed AgriTrack.")
