import sys
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtWidgets import QHeaderView
from lizard_lodge import Ui_lizardlodge

DATA_FILE = "data/reservations.txt"
AUTH_FILE = "data/authorized.txt"

class App(QtWidgets.QDialog):
    def __init__(self):
        super().__init__()
        self.ui = Ui_lizardlodge()
        self.ui.setupUi(self)
        self.resize(1000, 600)

        # Initial UI tweaks
        pwd_edit = self.ui.linePassword
        if pwd_edit:
            pwd_edit.setEchoMode(QtWidgets.QLineEdit.Password)

        tabw = self.ui.tabWidget
        if tabw:
            for i in (1, 2, 3):  # disable tabs until login: 0=Login, 1=Bookings, 2=New, 3=Contact
                tabw.setTabEnabled(i, False)

        # Models / state
        self.ui.group_model = QtGui.QStandardItemModel(self)
        group_list = self.ui.listGroupEntries
        if group_list:
            group_list.setModel(self.ui.group_model)

        # Connections
        self.ui.pushButtonLogin.clicked.connect(self.handle_login)

        # Bookings tab buttons
        self.ui.buttonExit.clicked.connect(self.close)
        self.ui.buttonSave.clicked.connect(self.save_bookings)
        self.ui.buttonNewRow.clicked.connect(self.switch_to_new_tab)
        self.ui.buttonRemoveRow.clicked.connect(self.remove_row)

        # New Booking tab buttons
        self.ui.buttonAddToGroup.clicked.connect(self.add_to_group)
        self.ui.buttonCancelGroup.clicked.connect(self.cancel_selection)
        self.ui.buttonToContactNext.clicked.connect(lambda: self.ui.tabWidget.setCurrentIndex(3))

        # Contact tab buttons
        self.ui.buttonSubmit.clicked.connect(self.submit_booking)
        self.ui.buttonBackToNew.clicked.connect(lambda: self.ui.tabWidget.setCurrentIndex(2))

        # Date
        self.update_date()
        timer = QtCore.QTimer(self)
        timer.timeout.connect(self.update_date)
        timer.start(60000 * 60 * 24)
                
        # Clock
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.update_clock)
        self.timer.start(1000)
        #self.update_clock()

        # Bookings table setup
        self.init_table()
        self.load_bookings_silent()

    # [=================] Login [=================] Tab/Page 1
    def handle_login(self):
        user_edit = self.ui.lineUsername
        pwd_edit = self.ui.linePassword
        tabw = self.ui.tabWidget
        user = user_edit.text().strip() if user_edit else ""
        pwd = pwd_edit.text().strip() if pwd_edit else ""

        if not user or not pwd:
            QtWidgets.QMessageBox.warning(self, "Login failed", "Please enter valid credentials.")
            return
        # Read authorized.txt in format username|password
        pairs = set()
        try:
            with open(AUTH_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or "|" not in line:
                        continue
                    u, p = line.split("|", 1)
                    pairs.add((u.strip(), p.strip()))
        except FileNotFoundError:
            QtWidgets.QMessageBox.critical(self, "Missing file", f"Credentials file not found: {AUTH_FILE}")
            return
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Failed to read credentials: {e}")
            return

        if (user, pwd) in pairs:
            if tabw:
                for i in (1, 2, 3):
                    tabw.setTabEnabled(i, True)
                tabw.setCurrentIndex(1)
            if pwd_edit:
                pwd_edit.clear()
        else:
            QtWidgets.QMessageBox.warning(self, "Login failed", "Invalid username or password.")

    # Update date display
    def update_date(self):
        current_date = QtCore.QDate.currentDate().toString("dd-MM-yyyy")
        self.ui.labelTime.setText(current_date)
    
    # Update clock display
    def update_clock(self):
        self.ui.label.setText(QtCore.QTime.currentTime().toString("HH:mm:ss"))

    # [=================] Bookings table (tabBookings) [=================] Tab/Page 2
    def init_table(self):
        headers = ["Date", "Name", "Age", "Group", "Type", "Phone", "Email", "Business"]
        tbl = self.ui.tableBookings
        if tbl:
            tbl.setColumnCount(len(headers))
            tbl.setHorizontalHeaderLabels(headers)
            tbl.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
            # Set col width for visual
            tbl.setColumnWidth(0, 90)
            tbl.setColumnWidth(1, 100)
            tbl.setColumnWidth(2, 20)
            tbl.setColumnWidth(3, 150)
            tbl.setColumnWidth(4, 80)
            tbl.setColumnWidth(5, 100)
            tbl.setColumnWidth(6, 200)
            tbl.setColumnWidth(7, 100)

    # Add a blank row in the bookings table
    def switch_to_new_tab(self):
            self.ui.tabWidget.setCurrentIndex(2)

    # Remove selected rows in the bookings table
    def remove_row(self):
        tbl = self.ui.tableBookings
        if tbl:
            rows = sorted({i.row() for i in tbl.selectedIndexes()}, reverse=True)
            for r in rows:
                tbl.removeRow(r)

    # Save all booking data to file
    def save_bookings(self):
        tbl = self.ui.tableBookings
        if not tbl:
            return
        try:
            lines = []
            for r in range(tbl.rowCount()):
                row_vals = []
                for c in range(tbl.columnCount()):
                    item = tbl.item(r, c)
                    row_vals.append("" if item is None else item.text())
                lines.append(",".join(row_vals) + "\n")
            QtCore.QDir().mkpath("data")
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                f.writelines(lines)
            QtWidgets.QMessageBox.information(self, "Saved", "Bookings saved")
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Save failed: {e}")

    # Load bookings quietly from file to table
    def load_bookings_silent(self):
        tbl = self.ui.tableBookings
        if not tbl:
            return
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    parts = [p.strip() for p in line.rstrip("\n").split(",")]
                    row = tbl.rowCount()
                    tbl.insertRow(row)
                    for c, val in enumerate(parts[:tbl.columnCount()]):
                        tbl.setItem(row, c, QtWidgets.QTableWidgetItem(val))
        except FileNotFoundError:
            pass

    # [=================] New Booking (tabNewBookings) [=================] Tab/Page 3
    def selected_group(self):
        names = [
            "chkSunrise6AM", "chkGroup1_8AM", "chkGroup2_10AM",
            "chkGroup3_12PM", "chkGroup4_2PM", "chkGroup5_4PM", "chSunset6PM"
        ]
        for n in names:
            w = getattr(self.ui, n, None)
            if w and w.isChecked():
                return w.text()
        return ""

    # Add guest to group list
    def add_to_group(self):
        name_edit = self.ui.lineGuestName
        spin_age = self.ui.spinGuestAge
        calendar = self.ui.calendarBookingDate
        group_list = self.ui.listGroupEntries

        name = name_edit.text().strip() if name_edit else ""
        age = spin_age.value() if spin_age else 0
        date = calendar.selectedDate().toString("dd-MM-yyyy") if calendar else ""
        group = self.selected_group()

        if not name or not group:
            QtWidgets.QMessageBox.warning(self, "Missing", "Enter name and select group.")
            return
        item_text = f"{date} | {name} ({age}) | {group}"
        item = QtGui.QStandardItem(item_text)
        self.ui.group_model.appendRow(item)
        if group_list:
            group_list.setCurrentIndex(self.ui.group_model.index(self.ui.group_model.rowCount() - 1))

    # Remove selected item(s) from group list
    def cancel_selection(self):
        group_list = self.ui.listGroupEntries
        if not group_list:
            return
        for idx in group_list.selectedIndexes():
            self.ui.group_model.removeRow(idx.row())

    # [=================] Contact (tabContactInfo)  [=================] Tab/Page 4
    def submit_booking(self):
        if self.ui.group_model.rowCount() == 0:
            QtWidgets.QMessageBox.warning(self, "No group", "Add at least one group entry.")
            return
        entry = self.ui.group_model.item(0).text()
        parts = [p.strip() for p in entry.split("|")]
        if len(parts) < 3:
            QtWidgets.QMessageBox.warning(self, "Error", "Malformed group entry.")
            return

        date = parts[0]
        name_age = parts[1]
        group = parts[2]

        # Parse name and age
        if "(" in name_age and name_age.endswith(")"):
            name = name_age[:name_age.rfind("(")].strip()
            try:
                age = int(name_age[name_age.rfind("(") + 1:-1])
            except:
                age = ""
        else:
            name = name_age
            age = ""

        phone = self.ui.linePhone.text().strip() if self.ui.linePhone else ""
        email = self.ui.lineEmail.text().strip() if self.ui.lineEmail else ""

        # Determine booking type & business name
        btype = "Business" if (self.ui.radioBusiness.isChecked() if self.ui.radioBusiness else False) else "Personal"
        bname = self.ui.lineBusinessName.text().strip() if (btype == "Business" and self.ui.lineBusinessName) else ""

        # Add to bookings table
        tbl = self.ui.tableBookings
        if tbl:
            row = tbl.rowCount()
            tbl.insertRow(row)
            vals = [date, name, str(age), group, btype, phone, email, bname]
            for col, val in enumerate(vals):
                tbl.setItem(row, col, QtWidgets.QTableWidgetItem(val))


        try:
            QtCore.QDir().mkpath("data")
            with open(DATA_FILE, "a", encoding="utf-8") as f:
                f.write(",".join(vals) + "\n")
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"File write failed: {e}")
            return

        QtWidgets.QMessageBox.information(self, "Success", "Booking submitted.")
        self.ui.tabWidget.setCurrentIndex(1)  # back to Bookings tab


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = App()
    window.show()
    sys.exit(app.exec_())
