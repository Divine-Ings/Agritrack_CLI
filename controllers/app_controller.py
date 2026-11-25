from datetime import date

import psycopg2

from models.crop import CropBatch
from models.database import Database
from models.farmer import Farmer
from models.price import CropPrice, PriceQuote
from models.user import User
from views.menu_view import MenuView


class AgriTrackApp:
    """The controller that runs AgriTrack."""

    def __init__(self):
        self.db = Database()
        self.view = MenuView()
        self.user = None
        self.running = True

    def start(self):
        self.view.show_banner()
        self.db.connect()
        self.db.create_tables()
        self.db.seed()
        self.view.show_message("Database ready.")
        while self.running:
            self.user = self.login_screen()
            if self.user is None:
                break
            self.home_menu()
        self.view.show_message("Goodbye.")

    def login_screen(self):
        self.view.show_login_help()
        while True:
            username = self.view.ask_text("Username")
            if username == "0":
                return None
            password = self.view.ask_text("Password")
            user = User.login(self.db, username, password)
            if user is None:
                self.view.show_blank_line()
                continue
            self.view.show_message("Signed in as " + user.full_name + " (" + user.role + ").")
            return user

    def chose_exit(self, choice):
        """E or exit closes the whole program from any menu."""
        if choice.lower() in ["e", "exit"]:
            self.running = False
            return True
        return False

    def home_menu(self):
        while self.running:
            self.view.show_home_menu(self.user)
            choice = self.view.ask_choice().lower()
            if choice == "0":
                self.view.show_message("Logged out.")
                return
            if self.chose_exit(choice):
                return
            try:
                self.open_choice(choice)
            except psycopg2.Error as error:
                self.view.show_blank_line()
                self.view.show_message("Not saved. " + self.friendly_error(error))
                self.view.pause()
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
            self.view.show_message("Only an admin can do that.")
        else:
            self.view.show_message("That is not one of the menu numbers. Try again.")

    def friendly_error(self, error):
        text = str(error).lower()
        if "phone" in text:
            return "That phone number is already registered."
        if "username" in text:
            return "That username is already taken."
        if "crop_batches_crop_name_fkey" in text or "crop_prices" in text:
            return "That crop has no base price yet. An admin must add it first."
        return "The database did not accept that change."

    def record_delivery(self):
        self.view.show_section("Record New Crop Delivery")
        farmers = Farmer.get_all(self.db, active_only=True)
        prices = CropPrice.get_all(self.db)
        if len(farmers) == 0:
            self.view.show_message("No farmers yet. Register a farmer first.")
            self.view.pause()
            return
        if len(prices) == 0:
            self.view.show_message("No crop prices yet. Ask an admin to set a base price first.")
            self.view.pause()
            return
        self.view.show_message("Active farmers:")
        self.view.show_farmers(farmers)
        farmer_id = self.view.ask_code("Farmer code", "FRM")
        farmer = Farmer.get_by_id(self.db, farmer_id)
        if farmer is None or farmer.is_active is not True:
            self.view.show_message("Choose an active farmer.")
            self.view.pause()
            return
        self.view.show_message("Crops with a base price:")
        self.view.show_prices(prices)
        crop_name = self.view.ask_text("Crop name").title()
        if CropPrice.get(self.db, crop_name) is None:
            self.view.show_message("That crop has no base price. An admin must add it first.")
            self.view.pause()
            return
        weight = self.view.ask_float("Weight in kg", 0.01, 1000000)
        storage_bin = self.view.ask_text("Storage bin (example Bin-A1)")
        shelf_life = self.view.ask_int("Shelf life in days", 1, 3650)
        received = self.view.ask_date("Received date")
        if received > date.today():
            self.view.show_message("Received date cannot be in the future.")
            self.view.pause()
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
        self.view.show_blank_line()
        self.view.show_message(
            "SUCCESS: Crop batch " + saved.code() + " saved to " + saved.storage_bin + "!"
        )
        self.view.show_message("Days left: " + str(saved.days_left) + " [" + saved.label() + "]")
        self.view.pause()

    def view_stock(self):
        self.view.show_section("Stored Crops and Expiry Warnings")
        self.view.show_message("Which batches should I show?")
        self.view.show_message("  1. Crops still in storage")
        self.view.show_message("  2. Every batch, including sold and spoiled")
        self.view.show_message("  0. Back")
        self.view.show_message("  E. Exit program")
        choice = self.view.ask_choice()
        if choice == "0" or self.chose_exit(choice):
            return
        if choice == "2":
            batches = CropBatch.get_all(self.db)
        elif choice == "1":
            batches = CropBatch.get_in_storage(self.db)
        else:
            self.view.show_message("That is not one of the menu numbers. Try again.")
            return
        self.view.show_batches(batches)
        self.view.pause()

    def calculate_price(self):
        self.view.show_section("Calculate Recommended Selling Price")
        batch_id = self.view.ask_code("Batch code", "BTH")
        batch = CropBatch.get_by_id(self.db, batch_id)
        if batch is None:
            self.view.show_message("No batch with that code.")
            self.view.pause()
            return
        if batch.status != "in_storage":
            self.view.show_message("Only batches still in storage can be priced.")
            self.view.pause()
            return
        crop_price = CropPrice.get(self.db, batch.crop_name)
        if crop_price is None:
            self.view.show_message("That crop has no base price. An admin must set one first.")
            self.view.pause()
            return
        self.view.show_one_batch(batch)
        self.view.show_message("Formula: (base cost + transport per kg) x (1 + margin / 100)")
        transport = self.view.ask_float("Transport cost per kg in RWF", 0, 10000000)
        margin = self.view.ask_float("Profit margin percent", 0, 100)
        quote = PriceQuote(crop_price.base_cost, transport, margin, batch.weight_kg)
        quote.calculate()
        quote.save(self.db, batch.batch_id, self.user.user_id)
        self.view.show_quote_result(quote)
        self.view.pause()

    def search_stock(self):
        self.view.show_section("Search Records")
        self.view.show_message("Search by")
        self.view.show_message("  1. Farmer name")
        self.view.show_message("  2. Crop name")
        self.view.show_message("  0. Back")
        self.view.show_message("  E. Exit program")
        choice = self.view.ask_choice()
        if choice == "0" or self.chose_exit(choice):
            return
        if choice == "1":
            kind = "farmer"
        elif choice == "2":
            kind = "crop"
        else:
            self.view.show_message("That is not one of the menu numbers. Try again.")
            return
        text = self.view.ask_text("Search text")
        if len(text) < 2:
            self.view.show_message("Type at least 2 characters to search.")
            self.view.pause()
            return
        batches = CropBatch.search(self.db, kind, text)
        if len(batches) == 0:
            self.view.show_message("No results found.")
        else:
            self.view.show_batches(batches)
        self.view.pause()

    def farmer_menu(self):
        while self.running:
            self.view.show_blank_line()
            self.view.show_message("Manage farmers")
            self.view.show_message("  1. Register a farmer")
            self.view.show_message("  2. List active farmers")
            self.view.show_message("  3. List every farmer")
            self.view.show_message("  4. Update a farmer")
            self.view.show_message("  5. Remove or deactivate a farmer")
            self.view.show_message("  0. Back")
            self.view.show_message("  E. Exit program")
            choice = self.view.ask_choice()
            if choice == "0" or self.chose_exit(choice):
                return
            if choice == "1":
                self.register_farmer()
            elif choice == "2":
                self.view.show_farmers(Farmer.get_all(self.db, active_only=True))
                self.view.pause()
            elif choice == "3":
                self.view.show_farmers(Farmer.get_all(self.db))
                self.view.pause()
            elif choice == "4":
                self.update_farmer()
            elif choice == "5":
                self.remove_farmer()
            else:
                self.view.show_message("That is not one of the menu numbers. Try again.")

    def register_farmer(self):
        self.view.show_section("Register a farmer")
        full_name = self.view.ask_text("Farmer name")
        phone = self.view.ask_text("Phone number").replace(" ", "")
        village = self.view.ask_text("Village")
        farmer = Farmer(None, full_name, phone, village, True)
        farmer.save(self.db)
        self.view.show_blank_line()
        self.view.show_message("SUCCESS: " + farmer.code() + " " + farmer.full_name + " saved.")
        self.view.pause()

    def update_farmer(self):
        self.view.show_section("Update a farmer")
        farmer = Farmer.get_by_id(self.db, self.view.ask_code("Farmer code", "FRM"))
        if farmer is None:
            self.view.show_message("No farmer with that code.")
            self.view.pause()
            return
        state = "active" if farmer.is_active else "inactive"
        self.view.show_message(
            farmer.code()
            + " "
            + farmer.full_name
            + " | "
            + farmer.phone_number
            + " | "
            + farmer.village
            + " | "
            + state
        )
        self.view.show_message("What should change?")
        self.view.show_message("  1. Name")
        self.view.show_message("  2. Phone")
        self.view.show_message("  3. Village")
        self.view.show_message("  4. Activate or deactivate")
        self.view.show_message("  0. Back")
        choice = self.view.ask_choice()
        if choice == "0":
            return
        if choice == "1":
            farmer.full_name = self.view.ask_text("New name")
        elif choice == "2":
            farmer.phone_number = self.view.ask_text("New phone").replace(" ", "")
        elif choice == "3":
            farmer.village = self.view.ask_text("New village")
        elif choice == "4":
            answer = self.view.ask_text("Active (yes or no)").lower()
            if answer not in ["yes", "no"]:
                self.view.show_message("Type yes or no.")
                self.view.pause()
                return
            farmer.is_active = answer == "yes"
        else:
            self.view.show_message("That is not one of the menu numbers. Try again.")
            return
        farmer.save(self.db)
        self.view.show_message("SUCCESS: " + farmer.code() + " updated.")
        self.view.pause()

    def remove_farmer(self):
        self.view.show_section("Remove a farmer")
        farmer = Farmer.get_by_id(self.db, self.view.ask_code("Farmer code", "FRM"))
        if farmer is None:
            self.view.show_message("No farmer with that code.")
            self.view.pause()
            return
        self.view.show_message("You chose " + farmer.code() + " " + farmer.full_name + ".")
        typed = self.view.ask_text("Type DELETE to confirm")
        if typed.upper() != "DELETE":
            self.view.show_message("Cancelled.")
            self.view.pause()
            return
        result = farmer.remove(self.db)
        if result == "deleted":
            self.view.show_message("SUCCESS: " + farmer.code() + " deleted.")
        else:
            self.view.show_message(
                farmer.code() + " has deliveries, so the profile was deactivated instead of deleted."
            )
        self.view.pause()

    def batch_menu(self):
        while self.running:
            self.view.show_blank_line()
            self.view.show_message("Update or remove a stored batch")
            self.view.show_message("  1. Update a batch")
            self.view.show_message("  2. Remove a batch")
            self.view.show_message("  0. Back")
            self.view.show_message("  E. Exit program")
            choice = self.view.ask_choice()
            if choice == "0" or self.chose_exit(choice):
                return
            if choice == "1":
                self.update_batch()
            elif choice == "2":
                self.remove_batch()
            else:
                self.view.show_message("That is not one of the menu numbers. Try again.")

    def update_batch(self):
        self.view.show_section("Update a batch")
        batch = CropBatch.get_by_id(self.db, self.view.ask_code("Batch code", "BTH"))
        if batch is None:
            self.view.show_message("No batch with that code.")
            self.view.pause()
            return
        self.view.show_one_batch(batch)
        self.view.show_message("What should change?")
        self.view.show_message("  1. Weight")
        self.view.show_message("  2. Storage bin")
        self.view.show_message("  3. Shelf life")
        self.view.show_message("  4. Status")
        self.view.show_message("  5. Received date")
        self.view.show_message("  0. Back")
        choice = self.view.ask_choice()
        if choice == "0":
            return
        if choice == "1":
            batch.update_weight(self.db, self.view.ask_float("New weight in kg", 0.01, 1000000))
        elif choice == "2":
            batch.update_bin(self.db, self.view.ask_text("New storage bin"))
        elif choice == "3":
            batch.update_shelf_life(self.db, self.view.ask_int("New shelf life in days", 1, 3650))
        elif choice == "4":
            status = self.view.ask_text("Status (in_storage, sold, or spoiled)").lower()
            if status not in ["in_storage", "sold", "spoiled"]:
                self.view.show_message("Status must be in_storage, sold, or spoiled.")
                self.view.pause()
                return
            batch.update_status(self.db, status)
        elif choice == "5":
            received = self.view.ask_date("Received date")
            if received > date.today():
                self.view.show_message("Received date cannot be in the future.")
                self.view.pause()
                return
            batch.update_received(self.db, received)
        else:
            self.view.show_message("That is not one of the menu numbers. Try again.")
            return
        updated = CropBatch.get_by_id(self.db, batch.batch_id)
        self.view.show_message("SUCCESS: " + updated.code() + " updated. Flag: " + updated.label())
        self.view.pause()

    def remove_batch(self):
        self.view.show_section("Remove a batch")
        self.view.show_message("Removing a batch also removes its saved price quotes.")
        batch = CropBatch.get_by_id(self.db, self.view.ask_code("Batch code", "BTH"))
        if batch is None:
            self.view.show_message("No batch with that code.")
            self.view.pause()
            return
        self.view.show_one_batch(batch)
        typed = self.view.ask_text("Type DELETE to confirm")
        if typed.upper() != "DELETE":
            self.view.show_message("Cancelled.")
            self.view.pause()
            return
        code = batch.code()
        batch.delete(self.db)
        self.view.show_message("SUCCESS: " + code + " removed.")
        self.view.pause()

    def quote_menu(self):
        self.view.show_section("Price Quotes")
        quotes = PriceQuote.get_all(self.db)
        self.view.show_quotes(quotes)
        self.view.show_message("  1. Remove a quote")
        self.view.show_message("  0. Back")
        self.view.show_message("  E. Exit program")
        choice = self.view.ask_choice()
        if self.chose_exit(choice):
            return
        if choice != "1":
            return
        quote = PriceQuote.get_by_id(self.db, self.view.ask_code("Quote code", "QTE"))
        if quote is None:
            self.view.show_message("No quote with that code.")
            self.view.pause()
            return
        typed = self.view.ask_text("Type DELETE to confirm")
        if typed.upper() != "DELETE":
            self.view.show_message("Cancelled.")
            self.view.pause()
            return
        quote.delete(self.db)
        self.view.show_message("SUCCESS: Quote removed.")
        self.view.pause()

    def staff_menu(self):
        if not self.user.is_admin():
            self.view.show_message("Only an admin can do that.")
            return
        while self.running:
            self.view.show_blank_line()
            self.view.show_message("Manage staff accounts")
            self.view.show_message("  1. List staff")
            self.view.show_message("  2. Add a staff account")
            self.view.show_message("  3. Update a staff account")
            self.view.show_message("  0. Back")
            self.view.show_message("  E. Exit program")
            choice = self.view.ask_choice()
            if choice == "0" or self.chose_exit(choice):
                return
            if choice == "1":
                self.list_staff()
            elif choice == "2":
                self.add_staff()
            elif choice == "3":
                self.update_staff()
            else:
                self.view.show_message("That is not one of the menu numbers. Try again.")

    def list_staff(self):
        self.view.show_section("Staff accounts")
        self.view.show_staff(User.get_all(self.db))
        self.view.pause()

    def add_staff(self):
        self.view.show_section("Add a staff account")
        username = self.view.ask_text("Username")
        full_name = self.view.ask_text("Full name")
        role = self.view.ask_text("Role (admin or storekeeper)").lower()
        password = self.view.ask_text("Temporary password (at least 6 characters)")
        again = self.view.ask_text("Type the password again")
        if password != again:
            self.view.show_message("Those passwords did not match.")
            self.view.pause()
            return
        person = User(None, username, full_name, role, True)
        if person.save_new(self.db, password):
            self.view.show_blank_line()
            self.view.show_message(
                "SUCCESS: Account " + person.username + " saved as " + person.role + "."
            )
        self.view.pause()

    def update_staff(self):
        self.view.show_section("Update a staff account")
        person = User.get_by_id(self.db, self.view.ask_int("User ID", 1, 1000000))
        if person is None:
            self.view.show_message("That staff account does not exist.")
            self.view.pause()
            return
        self.view.show_message("What should change?")
        self.view.show_message("  1. Full name")
        self.view.show_message("  2. Password")
        self.view.show_message("  3. Activate or deactivate")
        self.view.show_message("  0. Back")
        choice = self.view.ask_choice()
        if choice == "1":
            person.change_name(self.db, self.view.ask_text("New full name"))
            self.view.show_message("SUCCESS: " + person.username + " updated.")
        elif choice == "2":
            password = self.view.ask_text("New password (at least 6 characters)")
            again = self.view.ask_text("Type the password again")
            if password != again:
                self.view.show_message("Those passwords did not match.")
                self.view.pause()
                return
            if person.change_password(self.db, password):
                self.view.show_message("SUCCESS: Password updated for " + person.username + ".")
        elif choice == "3":
            answer = self.view.ask_text("Active (yes or no)").lower()
            if answer not in ["yes", "no"]:
                self.view.show_message("Type yes or no.")
                self.view.pause()
                return
            if person.set_active(self.db, answer == "yes", self.user):
                state = "active" if person.is_active else "inactive"
                self.view.show_message("SUCCESS: " + person.username + " is now " + state + ".")
        elif choice == "0":
            return
        else:
            self.view.show_message("That is not one of the menu numbers. Try again.")
            return
        self.view.pause()

    def base_price_menu(self):
        if not self.user.is_admin():
            self.view.show_message("Only an admin can do that.")
            return
        while self.running:
            self.view.show_blank_line()
            self.view.show_message("Set crop base prices")
            self.view.show_message("  1. List prices")
            self.view.show_message("  2. Add or update a price")
            self.view.show_message("  3. Remove a crop price")
            self.view.show_message("  0. Back")
            self.view.show_message("  E. Exit program")
            choice = self.view.ask_choice()
            if choice == "0" or self.chose_exit(choice):
                return
            if choice == "1":
                self.list_prices()
            elif choice == "2":
                self.set_price()
            elif choice == "3":
                self.remove_price()
            else:
                self.view.show_message("That is not one of the menu numbers. Try again.")

    def list_prices(self):
        self.view.show_section("Crop base prices")
        prices = CropPrice.get_all(self.db)
        if len(prices) == 0:
            self.view.show_message("No crop prices yet.")
        else:
            for price in prices:
                self.view.show_message(price.crop_name + "  " + f"{price.base_cost:,.2f} RWF/kg")
        self.view.pause()

    def set_price(self):
        self.view.show_section("Add or update a crop price")
        crop_name = self.view.ask_text("Crop name").title()
        amount = self.view.ask_float("Base cost per kg in RWF", 0, 10000000)
        price = CropPrice(crop_name, amount)
        price.save(self.db, self.user.user_id)
        self.view.show_blank_line()
        self.view.show_message(
            "SUCCESS: " + price.crop_name + " base price is " + f"{price.base_cost:,.2f} RWF/kg."
        )
        self.view.pause()

    def remove_price(self):
        self.view.show_section("Remove a crop price")
        crop_name = self.view.ask_text("Crop name").title()
        price = CropPrice.get(self.db, crop_name)
        if price is None:
            self.view.show_message("That crop price does not exist.")
            self.view.pause()
            return
        typed = self.view.ask_text("Type DELETE to confirm")
        if typed.upper() != "DELETE":
            self.view.show_message("Cancelled.")
            self.view.pause()
            return
        if price.delete(self.db):
            self.view.show_message("SUCCESS: Crop price removed.")
        self.view.pause()
