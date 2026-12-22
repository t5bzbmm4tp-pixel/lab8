from datetime import datetime
from enum import Enum
import tkinter as tk
from tkinter import messagebox, ttk


class RequestStatus(Enum):
    """Статусы заявки пассажира на билет."""

    CREATED = "Создана"
    TRAIN_SELECTED = "Поезд выбран"
    INVOICED = "Выставлен счет"


class InvoiceStatus(Enum):
    """Статусы счета на оплату билета."""

    UNPAID = "Не оплачен"
    PAID = "Оплачен"


class User:
    """Базовый класс пользователя системы железнодорожной кассы."""

    def __init__(self, user_id: str, full_name: str, phone_number: str):
        self.userId = user_id
        self.fullName = full_name
        self.phoneNumber = phone_number


class Passenger(User):
    """Класс пассажира, оформляющего заявки и выбирающего поезд."""

    def __init__(
        self,
        user_id: str,
        full_name: str,
        phone_number: str,
        passport_number: str,
    ):
        super().__init__(user_id, full_name, phone_number)
        self.passportNumber = passport_number
        self.requests = []
        self.invoices = []

    def create_request(
        self,
        destination: str,
        travel_date: str,
        travel_time: str,
    ):
        """Создает новую заявку на билет до указанной станции, даты и времени."""
        req_id = f"REQ-{len(self.requests) + 1:03d}"
        request = TicketRequest(
            request_id=req_id,
            passenger=self,
            destination=destination.strip(),
            travel_date=travel_date.strip(),
            travel_time=travel_time.strip(),
        )
        self.requests.append(request)
        return request

    def select_train(self, request, train):
        """Выбирает подходящий поезд по заявке и формирует счет на оплату."""
        if train.availableSeats <= 0:
            return None
        request.selectedTrain = train
        request.status = RequestStatus.INVOICED
        train.availableSeats -= 1

        inv_id = f"INV-{len(self.invoices) + 1:03d}"
        invoice = Invoice(
            invoice_id=inv_id,
            request=request,
            train=train,
            amount=train.ticketPrice,
            issued_date=datetime.now().strftime("%Y-%m-%d"),
        )
        self.invoices.append(invoice)
        return invoice

    def view_summary(self) -> str:
        """Формирует текстовую сводку по заявкам и счетам пассажира."""
        text = (
            f"Пассажир: {self.fullName} (ID: {self.userId})\n"
            f"Телефон: {self.phoneNumber} | Паспорт: {self.passportNumber}\n\n"
            f"Заявки ({len(self.requests)}):\n"
        )
        if not self.requests:
            text += "- Заявок пока нет.\n"
        for req in self.requests:
            train_info = req.selectedTrain.trainNumber if req.selectedTrain else "не выбран"
            text += (
                f"- [{req.requestId}] {req.destination} | {req.travelDate} {req.travelTime} "
                f"| Поезд: {train_info} | Статус: {req.status.value}\n"
            )
        text += f"\nСчета ({len(self.invoices)}):\n"
        if not self.invoices:
            text += "- Счетов пока нет.\n"
        for inv in self.invoices:
            text += (
                f"- [{inv.invoiceId}] Поезд {inv.train.trainNumber} ({inv.train.destination}) "
                f"| {inv.amount:.2f} BYN | Статус: {inv.status.value}\n"
            )
        return text


class Administrator(User):
    """Класс администратора, управляющего списком зарегистрированных пассажиров."""

    def __init__(
        self,
        user_id: str,
        full_name: str,
        phone_number: str,
        position: str,
    ):
        super().__init__(user_id, full_name, phone_number)
        self.position = position

    def register_passenger(
        self,
        passengers: list,
        full_name: str,
        phone_number: str,
        passport_number: str,
    ):
        """Регистрирует нового пассажира в общем списке."""
        next_num = len(passengers) + 1
        existing_ids = {p.userId for p in passengers}
        while f"P{next_num:03d}" in existing_ids:
            next_num += 1
        passenger = Passenger(
            user_id=f"P{next_num:03d}",
            full_name=full_name.strip(),
            phone_number=phone_number.strip(),
            passport_number=passport_number.strip(),
        )
        passengers.append(passenger)
        return passenger

    def update_passenger(
        self,
        passenger: Passenger,
        full_name: str,
        phone_number: str,
        passport_number: str,
    ):
        """Обновляет контактные и паспортные данные пассажира."""
        passenger.fullName = full_name.strip()
        passenger.phoneNumber = phone_number.strip()
        passenger.passportNumber = passport_number.strip()

    def remove_passenger(self, passengers: list, passenger_id: str) -> bool:
        """Удаляет пассажира из списка зарегистрированных по идентификатору."""
        for idx, p in enumerate(passengers):
            if p.userId == passenger_id:
                del passengers[idx]
                return True
        return False


class Train:
    """Класс поезда с маршрутом, расписанием, ценой и свободными местами."""

    def __init__(
        self,
        train_number: str,
        route_name: str,
        destination: str,
        departure_date: str,
        departure_time: str,
        ticket_price: float,
        available_seats: int,
    ):
        self.trainNumber = train_number
        self.routeName = route_name
        self.destination = destination
        self.departureDate = departure_date
        self.departureTime = departure_time
        self.ticketPrice = ticket_price
        self.availableSeats = available_seats

    def matches(self, destination: str, travel_date: str, travel_time: str) -> bool:
        """Проверяет соответствие поезда параметрам заявки пассажира."""
        if destination and destination.lower() not in self.destination.lower():
            return False
        if travel_date and self.departureDate != travel_date:
            return False
        if travel_time and self.departureTime < travel_time:
            return False
        return self.availableSeats > 0


class TicketRequest:
    """Класс заявки пассажира на приобретение железнодорожного билета."""

    def __init__(
        self,
        request_id: str,
        passenger: Passenger,
        destination: str,
        travel_date: str,
        travel_time: str,
    ):
        self.requestId = request_id
        self.passenger = passenger
        self.destination = destination
        self.travelDate = travel_date
        self.travelTime = travel_time
        self.selectedTrain = None
        self.status = RequestStatus.CREATED


class Invoice:
    """Класс счета на оплату выбранного поезда."""

    def __init__(
        self,
        invoice_id: str,
        request: TicketRequest,
        train: Train,
        amount: float,
        issued_date: str,
    ):
        self.invoiceId = invoice_id
        self.request = request
        self.train = train
        self.amount = amount
        self.issuedDate = issued_date
        self.status = InvoiceStatus.UNPAID

    def mark_as_paid(self):
        """Отмечает счет как оплаченный."""
        self.status = InvoiceStatus.PAID

    def format_receipt(self) -> str:
        """Возвращает подробную текстовую форму счета на оплату."""
        return (
            f"СЧЕТ НА ОПЛАТУ № {self.invoiceId}\n"
            f"Дата выставления: {self.issuedDate}\n"
            f"Заявка: {self.request.requestId}\n"
            f"Пассажир: {self.request.passenger.fullName} "
            f"(паспорт {self.request.passenger.passportNumber})\n"
            f"Поезд: {self.train.trainNumber} ({self.train.routeName})\n"
            f"Станция назначения: {self.train.destination}\n"
            f"Отправление: {self.train.departureDate} в {self.train.departureTime}\n"
            f"Сумма к оплате: {self.amount:.2f} BYN\n"
            f"Статус: {self.status.value}"
        )


class RailwaySystem:
    """Управляющий класс поиска подходящих поездов по заявке."""

    def __init__(self, trains: list):
        self.trains = trains

    def search_trains(self, destination: str, travel_date: str, travel_time: str) -> list:
        """Возвращает список поездов, удовлетворяющих условиям заявки."""
        return [
            t
            for t in self.trains
            if t.matches(destination.strip(), travel_date.strip(), travel_time.strip())
        ]


# Графический интерфейс Tkinter для системы «Железнодорожная касса»
class RailwayTicketApp:
    """Главное окно приложения «Система Железнодорожная касса»."""

    def __init__(self, root):
        self.root = root
        self.root.title("Система Железнодорожная касса")
        self.root.geometry("1180x640")

        # Инициализация тестовых данных (администратор, пассажиры, расписание поездов)
        self.admins = [
            Administrator("A001", "Соколов Игорь Викторович", "+375(29)612-40-18", "Старший кассир")
        ]
        self.passengers = [
            Passenger("P001", "Ковалев Андрей Сергеевич", "+375(29)745-12-30", "MP3481920"),
            Passenger("P002", "Новикова Елена Дмитриевна", "+375(33)611-84-09", "BM2910457"),
            Passenger("P003", "Морозов Артем Павлович", "+375(44)520-33-15", "KH4028811"),
        ]
        trains = [
            Train("701Б", "Минск — Брест", "Брест", "2026-12-20", "08:40", 34.50, 42),
            Train("657Б", "Минск — Брест", "Брест", "2026-12-20", "17:25", 26.80, 19),
            Train("715Б", "Минск — Гомель", "Гомель", "2026-12-20", "09:15", 31.20, 35),
            Train("729Б", "Минск — Гродно", "Гродно", "2026-12-21", "11:05", 28.90, 27),
            Train("703Б", "Минск — Витебск", "Витебск", "2026-12-21", "16:50", 29.40, 31),
        ]
        self.system = RailwaySystem(trains)
        self.active_request = None
        self.matched_trains = list(trains)

        self.create_widgets()

    def create_widgets(self):
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.tab_search = ttk.Frame(notebook)
        notebook.add(self.tab_search, text="Заявка и Поиск поезда")
        self.setup_search_tab()

        self.tab_invoices = ttk.Frame(notebook)
        notebook.add(self.tab_invoices, text="Счета на оплату")
        self.setup_invoices_tab()

        self.tab_admin = ttk.Frame(notebook)
        notebook.add(self.tab_admin, text="Кабинет Администратора")
        self.setup_admin_tab()

    def setup_search_tab(self):
        req_frame = ttk.LabelFrame(
            self.tab_search,
            text="Оформление заявки на билет",
            padding=10,
        )
        req_frame.pack(fill="x", padx=10, pady=6)

        ttk.Label(req_frame, text="Пассажир:").grid(row=0, column=0, sticky="w", pady=2)
        self.passenger_cb = ttk.Combobox(req_frame, state="readonly", width=36)
        self.passenger_cb.grid(row=0, column=1, padx=6, pady=2)

        ttk.Label(req_frame, text="Станция назначения:").grid(row=0, column=2, sticky="w", pady=2)
        self.dest_entry = ttk.Entry(req_frame, width=22)
        self.dest_entry.grid(row=0, column=3, padx=6, pady=2)
        self.dest_entry.insert(0, "Брест")

        ttk.Label(req_frame, text="Дата поездки:").grid(row=1, column=0, sticky="w", pady=2)
        self.date_entry = ttk.Entry(req_frame, width=20)
        self.date_entry.grid(row=1, column=1, sticky="w", padx=6, pady=2)
        self.date_entry.insert(0, "2026-12-20")

        ttk.Label(req_frame, text="Время (не ранее):").grid(row=1, column=2, sticky="w", pady=2)
        self.time_entry = ttk.Entry(req_frame, width=22)
        self.time_entry.grid(row=1, column=3, padx=6, pady=2)
        self.time_entry.insert(0, "08:30")

        ttk.Button(
            req_frame,
            text="Создать заявку и найти поезда",
            command=self.handle_search,
        ).grid(row=2, column=1, sticky="w", padx=6, pady=6)

        ttk.Button(
            req_frame,
            text="Показать все поезда",
            command=self.show_all_trains,
        ).grid(row=2, column=3, sticky="w", padx=6, pady=6)

        trains_frame = ttk.LabelFrame(
            self.tab_search,
            text="Подходящие поезда",
            padding=10,
        )
        trains_frame.pack(fill="both", expand=True, padx=10, pady=6)

        cols = ("Num", "Route", "Dest", "Date", "Time", "Price", "Seats")
        self.train_tree = ttk.Treeview(trains_frame, columns=cols, show="headings", height=10)
        headers = {
            "Num": "Поезд",
            "Route": "Маршрут",
            "Dest": "Станция",
            "Date": "Дата",
            "Time": "Время",
            "Price": "Цена (BYN)",
            "Seats": "Мест",
        }
        for key, label in headers.items():
            self.train_tree.heading(key, text=label)
        self.train_tree.pack(fill="both", expand=True, pady=4)

        ttk.Button(
            trains_frame,
            text="Выбрать поезд и сформировать счет",
            command=self.handle_select_train,
        ).pack(anchor="w", pady=4)

        self.refresh_passenger_combobox()
        self.refresh_trains_table(self.matched_trains)

    def setup_invoices_tab(self):
        frame = ttk.LabelFrame(
            self.tab_invoices,
            text="Выставленные счета на оплату",
            padding=10,
        )
        frame.pack(fill="both", expand=True, padx=10, pady=8)

        cols = ("ID", "Req", "Passenger", "Train", "Dest", "DateTime", "Amount", "Status")
        self.invoice_tree = ttk.Treeview(frame, columns=cols, show="headings", height=8)
        headers = {
            "ID": "№ счета",
            "Req": "Заявка",
            "Passenger": "Пассажир",
            "Train": "Поезд",
            "Dest": "Станция",
            "DateTime": "Отправление",
            "Amount": "Сумма (BYN)",
            "Status": "Статус",
        }
        for key, label in headers.items():
            self.invoice_tree.heading(key, text=label)
        self.invoice_tree.pack(fill="x", pady=4)
        self.invoice_tree.bind("<<TreeviewSelect>>", self.on_invoice_select)

        ttk.Button(
            frame,
            text="Оплатить выбранный счет",
            command=self.handle_pay_invoice,
        ).pack(anchor="w", pady=4)

        self.receipt_text = tk.Text(frame, height=11, state="disabled")
        self.receipt_text.pack(fill="both", expand=True, pady=4)

    def setup_admin_tab(self):
        frame = ttk.LabelFrame(
            self.tab_admin,
            text="Управление списком зарегистрированных пассажиров",
            padding=10,
        )
        frame.pack(fill="both", expand=True, padx=10, pady=8)

        cols = ("ID", "Name", "Phone", "Passport")
        self.admin_tree = ttk.Treeview(frame, columns=cols, show="headings", height=8)
        headers = {
            "ID": "ID",
            "Name": "ФИО пассажира",
            "Phone": "Телефон",
            "Passport": "Паспорт",
        }
        for key, label in headers.items():
            self.admin_tree.heading(key, text=label)
        self.admin_tree.pack(fill="x", pady=4)
        self.admin_tree.bind("<<TreeviewSelect>>", self.on_admin_passenger_select)

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill="x", pady=5)
        ttk.Button(
            btn_frame,
            text="Добавить пассажира",
            command=self.open_add_passenger_dialog,
        ).pack(side="left", padx=4)
        ttk.Button(
            btn_frame,
            text="Редактировать",
            command=self.open_edit_passenger_dialog,
        ).pack(side="left", padx=4)
        ttk.Button(
            btn_frame,
            text="Удалить пассажира",
            command=self.handle_delete_passenger,
        ).pack(side="left", padx=4)

        self.admin_summary_text = tk.Text(frame, height=10, state="disabled")
        self.admin_summary_text.pack(fill="both", expand=True, pady=4)
        self.refresh_admin_table()

    def refresh_passenger_combobox(self):
        values = [f"{p.userId} - {p.fullName}" for p in self.passengers]
        self.passenger_cb["values"] = values
        if values:
            self.passenger_cb.current(0)

    def get_selected_passenger(self):
        val = self.passenger_cb.get()
        if not val:
            return None
        pid = val.split(" - ")[0]
        return next((p for p in self.passengers if p.userId == pid), None)

    def refresh_trains_table(self, trains: list):
        for row in self.train_tree.get_children():
            self.train_tree.delete(row)
        for t in trains:
            self.train_tree.insert(
                "",
                "end",
                values=(
                    t.trainNumber,
                    t.routeName,
                    t.destination,
                    t.departureDate,
                    t.departureTime,
                    f"{t.ticketPrice:.2f}",
                    t.availableSeats,
                ),
            )

    def refresh_invoices_table(self):
        for row in self.invoice_tree.get_children():
            self.invoice_tree.delete(row)
        for p in self.passengers:
            for inv in p.invoices:
                self.invoice_tree.insert(
                    "",
                    "end",
                    values=(
                        inv.invoiceId,
                        inv.request.requestId,
                        p.fullName,
                        inv.train.trainNumber,
                        inv.train.destination,
                        f"{inv.train.departureDate} {inv.train.departureTime}",
                        f"{inv.amount:.2f}",
                        inv.status.value,
                    ),
                )

    def refresh_admin_table(self):
        for row in self.admin_tree.get_children():
            self.admin_tree.delete(row)
        for p in self.passengers:
            self.admin_tree.insert(
                "",
                "end",
                values=(p.userId, p.fullName, p.phoneNumber, p.passportNumber),
            )

    def show_all_trains(self):
        self.active_request = None
        self.matched_trains = list(self.system.trains)
        self.refresh_trains_table(self.matched_trains)

    def handle_search(self):
        passenger = self.get_selected_passenger()
        if not passenger:
            messagebox.showerror("Ошибка", "Выберите зарегистрированного пассажира.")
            return
        dest = self.dest_entry.get().strip()
        date_str = self.date_entry.get().strip()
        time_str = self.time_entry.get().strip()
        if not dest or not date_str:
            messagebox.showwarning("Внимание", "Укажите станцию назначения и дату поездки.")
            return

        self.active_request = passenger.create_request(dest, date_str, time_str)
        self.matched_trains = self.system.search_trains(dest, date_str, time_str)
        self.refresh_trains_table(self.matched_trains)
        if not self.matched_trains:
            messagebox.showinfo("Поиск", "Подходящие поезда по заданным параметрам не найдены.")

    def handle_select_train(self):
        selected = self.train_tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите поезд из списка.")
            return
        passenger = self.get_selected_passenger()
        if not passenger:
            messagebox.showerror("Ошибка", "Выберите пассажира.")
            return

        train_num = self.train_tree.item(selected[0])["values"][0]
        train = next((t for t in self.system.trains if t.trainNumber == train_num), None)
        if not train:
            return

        if not self.active_request or self.active_request.passenger != passenger:
            self.active_request = passenger.create_request(
                train.destination, train.departureDate, train.departureTime
            )

        invoice = passenger.select_train(self.active_request, train)
        if not invoice:
            messagebox.showerror("Ошибка", "На выбранном поезде нет свободных мест.")
            return

        self.refresh_trains_table(self.matched_trains)
        self.refresh_invoices_table()
        messagebox.showinfo("Успех", f"Счет {invoice.invoiceId} успешно сформирован!")

    def on_invoice_select(self, event):
        selected = self.invoice_tree.selection()
        if not selected:
            return
        inv_id = self.invoice_tree.item(selected[0])["values"][0]
        for p in self.passengers:
            for inv in p.invoices:
                if inv.invoiceId == inv_id:
                    self.receipt_text.config(state="normal")
                    self.receipt_text.delete("1.0", tk.END)
                    self.receipt_text.insert(tk.END, inv.format_receipt())
                    self.receipt_text.config(state="disabled")
                    return

    def handle_pay_invoice(self):
        selected = self.invoice_tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите счет для оплаты.")
            return
        inv_id = self.invoice_tree.item(selected[0])["values"][0]
        for p in self.passengers:
            for inv in p.invoices:
                if inv.invoiceId == inv_id:
                    inv.mark_as_paid()
                    self.refresh_invoices_table()
                    messagebox.showinfo("Успех", f"Счет {inv.invoiceId} оплачен!")
                    return

    def on_admin_passenger_select(self, event):
        selected = self.admin_tree.selection()
        if not selected:
            return
        pid = self.admin_tree.item(selected[0])["values"][0]
        passenger = next((p for p in self.passengers if p.userId == pid), None)
        if passenger:
            self.admin_summary_text.config(state="normal")
            self.admin_summary_text.delete("1.0", tk.END)
            self.admin_summary_text.insert(tk.END, passenger.view_summary())
            self.admin_summary_text.config(state="disabled")

    def open_add_passenger_dialog(self):
        top = tk.Toplevel(self.root)
        top.title("Регистрация пассажира")
        top.geometry("340x240")

        ttk.Label(top, text="ФИО:").pack(anchor="w", padx=10, pady=2)
        e_name = ttk.Entry(top, width=36)
        e_name.pack(padx=10, pady=2)

        ttk.Label(top, text="Телефон:").pack(anchor="w", padx=10, pady=2)
        e_phone = ttk.Entry(top, width=36)
        e_phone.pack(padx=10, pady=2)

        ttk.Label(top, text="Номер паспорта:").pack(anchor="w", padx=10, pady=2)
        e_pass = ttk.Entry(top, width=36)
        e_pass.pack(padx=10, pady=2)

        def save():
            if not e_name.get().strip() or not e_pass.get().strip():
                messagebox.showwarning("Внимание", "Заполните ФИО и номер паспорта.")
                return
            self.admins[0].register_passenger(
                self.passengers, e_name.get(), e_phone.get(), e_pass.get()
            )
            self.refresh_admin_table()
            self.refresh_passenger_combobox()
            top.destroy()

        ttk.Button(top, text="Сохранить", command=save).pack(pady=10)

    def open_edit_passenger_dialog(self):
        selected = self.admin_tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите пассажира для редактирования.")
            return
        pid = self.admin_tree.item(selected[0])["values"][0]
        passenger = next((p for p in self.passengers if p.userId == pid), None)
        if not passenger:
            return

        top = tk.Toplevel(self.root)
        top.title("Редактирование пассажира")
        top.geometry("340x240")

        ttk.Label(top, text="ФИО:").pack(anchor="w", padx=10, pady=2)
        e_name = ttk.Entry(top, width=36)
        e_name.insert(0, passenger.fullName)
        e_name.pack(padx=10, pady=2)

        ttk.Label(top, text="Телефон:").pack(anchor="w", padx=10, pady=2)
        e_phone = ttk.Entry(top, width=36)
        e_phone.insert(0, passenger.phoneNumber)
        e_phone.pack(padx=10, pady=2)

        ttk.Label(top, text="Номер паспорта:").pack(anchor="w", padx=10, pady=2)
        e_pass = ttk.Entry(top, width=36)
        e_pass.insert(0, passenger.passportNumber)
        e_pass.pack(padx=10, pady=2)

        def save():
            self.admins[0].update_passenger(
                passenger, e_name.get(), e_phone.get(), e_pass.get()
            )
            self.refresh_admin_table()
            self.refresh_passenger_combobox()
            top.destroy()

        ttk.Button(top, text="Сохранить", command=save).pack(pady=10)

    def handle_delete_passenger(self):
        selected = self.admin_tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите пассажира для удаления.")
            return
        pid = self.admin_tree.item(selected[0])["values"][0]
        if self.admins[0].remove_passenger(self.passengers, pid):
            self.refresh_admin_table()
            self.refresh_passenger_combobox()
            messagebox.showinfo("Успех", f"Пассажир {pid} удален из списка.")


if __name__ == "__main__":
    root = tk.Tk()
    app = RailwayTicketApp(root)
    root.mainloop()
