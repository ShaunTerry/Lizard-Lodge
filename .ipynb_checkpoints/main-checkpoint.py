import sys
from PyQt5 import QtCore, QtGui, QtWidgets
from lizard_lodge import Ui_lizardlodge

DATA_FILE = "data/reservations.txt"
AUTH_FILE = "data/authorized.txt"


class App(QtWidgets.QDialog):
    def __init__(self):
        super().__init__()
        self.ui = Ui_lizardlodge()
        self.ui.setupUi(self)

        # Helpers
        self._ = lambda *names: next((getattr(self.ui, n) for n in names if hasattr(self.ui, n)), None)

        # Initial UI
        pwd_edit = self.ui.linePassword
        if pwd_edit:
            pwd_edit.setEchoMode(QtWidgets.QLineEdit.Password)
        tabw = (self.ui.tabWidget)
        if tabw:
            for i in (1, 2, 3):  # disable tabs until login: 0=Login, 1=Bookings, 2=New, 3=Contact
                tabw.setTabEnabled(i, False)

        # State
        self.ui.group_model = QtGui.QStandardItemModel(self)
        group_list = self.ui.listGroupEntries
        if group_list:
            group_list.setModel(self.ui.group_model)

        # Connections
        self.ui.pushButtonLogin.clicked.connect(self.handle_login)
        # Bookings tab buttons
        self.ui.buttonExit.clicked.connect(self.close)
        self.ui.buttonSave.clicked.connect(self.save_bookings)
        self.ui.buttonNewRow.clicked.connect(self.add_booking_row)
        self.ui.buttonRemoveRow.clicked.connect(self.remove_booking_row)
        # New Booking tab
        self.ui.buttonAddToGroup.clicked.connect(self.add_to_group)
        self.ui.buttonCancelGroup.clicked.connect(self.cancel_group_sel)
        self.ui.buttonToContactNext.clicked.connect(lambda: tabw.setCurrentIndex(3))
        # Contact tab
        self.ui.buttonSubmit.clicked.connect(self.submit_booking)
        self.ui.buttonBackToNew.clicked.connect(lambda: tabw.setCurrentIndex(2))
        # Clock 
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.update_clock)
        self.timer.start(1000)
        self.update_clock()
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

    # Clock
    def update_clock(self):
        now = QtCore.QTime.currentTime().toString("HH:mm")
        lcd = self.ui.lcdClock

    # [=================] Bookings table (tabBookings) [=================] Tab/Page 2
    def init_table(self):
        headers = ["Date", "Name", "Age", "Group", "Type", "Phone", "Email", "Business"]
        tbl = self.ui.tableBookings
        if not tbl:
            return
        tbl.setColumnCount(len(headers))
        tbl.setHorizontalHeaderLabels(headers)
        tbl.horizontalHeader().setStretchLastSection(True)

    def add_booking_row(self):
        tbl = self.ui.tableWidget
        if not tbl:
            return
        row = tbl.rowCount()
        tbl.insertRow(row)

    def remove_booking_row(self):
        tbl = self.ui.tableWidget
        if not tbl:
            return
        rows = sorted({i.row() for i in tbl.selectedIndexes()}, reverse=True)
        for r in rows:
            tbl.removeRow(r)

    def save_bookings(self):
        tbl = self.ui.tableWidget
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
            QtWidgets.QMessageBox.information(self, "Saved", "Bookings saved.")
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Save failed: {e}")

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
            "chkGroup3_12PM", "chkGroup4_2PM", "chkGroup5_4PM", "chkSunset6PM"
        ]
        for n in names:
            w = self._(n)
            if w and hasattr(w, "isChecked") and w.isChecked():
                return w.text()
        return ""

    def add_to_group(self):
        name_edit = self.ui.lineGuestName
        spin_age = self.ui.spinGuestAge
        cal = self.ui.calendarBookingDate
        group_list = self.ui.listGroupEntries

        name = name_edit.text().strip() if name_edit else ""
        age = int(spin_age.value()) if spin_age else 0
        date = cal.selectedDate().toString("dd-MM-yyyy") if cal else ""
        grp = self.selected_group()

        if not name or not grp:
            QtWidgets.QMessageBox.warning(self, "Missing", "Enter name and select a group.")
            return
        item = QtGui.QStandardItem(f"{date} | {name} | {age} | {grp}")
        self.group_model.appendRow(item)
        if group_list:
            group_list.setCurrentIndex(self.group_model.index(self.group_model.rowCount() - 1, 0))

    def cancel_group_sel(self):
        group_list = self.ui.listGroupEntries
        if not group_list:
            return
        for idx in group_list.selectedIndexes():
            self.group_model.removeRow(idx.row())

    # [=================] Contact (tabContactInfo)  [=================] Tab/Page 4
    def submit_booking(self):
        if self.group_model.rowCount() == 0:
            QtWidgets.QMessageBox.warning(self, "No group", "Add at least one group entry.")
            return

        entry = self.group_model.item(0).text()
        # Parse "date | name (age) | group"
        parts = [p.strip() for p in entry.split("|")]
        date = parts if len(parts) > 0 else ""
        name_age = parts[3] if len(parts) > 1 else ""
        grp = parts[4] if len(parts) > 2 else ""
        name, age = name_age, ""
        if "(" in name_age and name_age.endswith(")"):
            name = name_age[:name_age.rfind("(")].strip()
            try:
                age = int(name_age[name_age.rfind("(") + 1:-1])
            except Exception:
                age = ""

        phone = (self.ui.linePhone.text().strip()
                 if self.ui.linePhone else "")
        email = (self.ui.lineEmail.text().strip()
                 if self.ui.lineEmail else "")
        radio_business = self.ui.radioBusiness
        btype = "Business" if (radio_business.isChecked() if radio_business else False) else "Personal"
        bname = (self.ui.lineBusinessName.text().strip()
                 if btype == "Business" and self.lineBusinessName else "")

        # Add a row to the Bookings table
        tbl = self.ui.tableBookings
        if not tbl:
            return
        row = tbl.rowCount()
        tbl.insertRow(row)
        vals = [date, name, str(age), grp, btype, phone, email, bname]
        for c, v in enumerate(vals):
            tbl.setItem(row, c, QtWidgets.QTableWidgetItem(v))

        # Append to file immediately
        try:
            QtCore.QDir().mkpath("data")
            with open(DATA_FILE, "a", encoding="utf-8") as f:
                f.write(",".join(vals) + "\n")
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Write failed: {e}")
            return

        QtWidgets.QMessageBox.information(self, "Booked", "Reservation submitted.")
        tabw = self._("tabWidget")
        if tabw:
            tabw.setCurrentIndex(1)


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    w = App()
    w.show()
    sys.exit(app.exec_())
