from tkinter import Tk, Label, Entry, Button, StringVar, messagebox, Frame
import database
from utils.validators import validate_credentials

class AuthPage(Frame):
    def __init__(self, master, on_auth_success=None):
        super().__init__(master)
        self.master = master
        self.on_auth_success = on_auth_success
        
        # Set fixed size
        self.master.geometry("800x700")
        self.master.resizable(False, False)
        
        self.connection = None
        self.db_host = StringVar(value="localhost")
        self.db_port = StringVar(value="5434")  # Default PostgreSQL port
        self.db_name = StringVar(value="marsdata")
        self.db_user = StringVar(value="postgres")
        self.db_password = StringVar(value="postgres")
        
        self.email = StringVar(value="admin@example.com")
        self.password = StringVar(value="12345")

        # Database connection frame
        self.db_frame = Frame(self)
        self.db_frame.grid(row=0, column=0, padx=5, pady=5)

        Label(self.db_frame, text="Host:").grid(row=0, sticky="w", padx=5, pady=5)
        Entry(self.db_frame, textvariable=self.db_host, width=40).grid(row=0, column=1, padx=5, pady=5)

        Label(self.db_frame, text="Port:").grid(row=1, sticky="w", padx=5, pady=5)
        Entry(self.db_frame, textvariable=self.db_port, width=40).grid(row=1, column=1, padx=5, pady=5)

        Label(self.db_frame, text="Database Name:").grid(row=2, sticky="w", padx=5, pady=5)
        Entry(self.db_frame, textvariable=self.db_name, width=40).grid(row=2, column=1, padx=5, pady=5)

        Label(self.db_frame, text="Username:").grid(row=3, sticky="w", padx=5, pady=5)
        Entry(self.db_frame, textvariable=self.db_user, width=40).grid(row=3, column=1, padx=5, pady=5)

        Label(self.db_frame, text="Password:").grid(row=4, sticky="w", padx=5, pady=5)
        Entry(self.db_frame, textvariable=self.db_password, show='*', width=40).grid(row=4, column=1, padx=5, pady=5)

        self.connect_button = Button(self, text='Connect to Database', command=self.connect_to_db)
        self.connect_button.grid(row=1, column=0, padx=5, pady=5)

        # Initially hide credential fields until connection is established
        self.credential_frame = Frame(self)
        self.credential_frame.grid(row=2, column=0, padx=5, pady=5)
        self.credential_frame.grid_remove()  # Hide initially

        Label(self.credential_frame, text="Email:").grid(row=0, sticky="w", padx=5, pady=5)
        Entry(self.credential_frame, textvariable=self.email, width=45).grid(row=0, column=1, padx=5, pady=5)

        Label(self.credential_frame, text="Password:").grid(row=1, sticky="w", padx=5, pady=5)
        Entry(self.credential_frame, textvariable=self.password, show='*', width=45).grid(row=1, column=1, padx=5, pady=5)

        self.submit_button = Button(self.credential_frame, text='Submit', command=self.submit_credentials)
        self.submit_button.grid(row=2, column=0, columnspan=2, padx=5, pady=5)

    def connect_to_db(self):
        host = self.db_host.get()
        port = self.db_port.get()
        dbname = self.db_name.get()
        user = self.db_user.get()
        password = self.db_password.get()
        
        if not host or not dbname or not user:
            messagebox.showerror("Error", "Please fill in all required database fields")
            return
    
        try:
            port = int(port)
        except ValueError:
            messagebox.showerror("Error", "Port must be a number")
            return
            
        self.connection = database.connect_to_database(host, port, dbname, user, password)
        if self.connection:
            # messagebox.showinfo("Success", "Connected to the database.")
            self.credential_frame.grid()  # Show credential fields
        else:
            messagebox.showerror("Error", "Failed to connect to the database.")

    def submit_credentials(self):
        if not self.connection:
            messagebox.showerror("Error", "Please connect to the database first")
            return
            
        email = self.email.get()
        password = self.password.get()
        
        if not email or not password:
            messagebox.showerror("Error", "Please enter both email and password")
            return
        
        # Validate input format
        is_valid, error_msg = validate_credentials(email, password)
        if not is_valid:
            messagebox.showerror("Error", error_msg)
            return
        
        if database.user_exists(self.connection, email, password):
            # messagebox.showinfo("Success", "Authentication successful!")
            if self.on_auth_success:
                # Pass the email to the callback
                self.on_auth_success(email)
        else:
            messagebox.showerror("Error", "Invalid credentials. Please try again.")

class WelcomePage:
    def __init__(self, master):
        master.title("Welcome Page")
        Label(master, text="You are welcome!").pack()

def main():
    root = Tk()
    root.geometry("800x700")
    root.resizable(False, False)
    auth_page = AuthPage(root)
    auth_page.pack()
    root.mainloop()

if __name__ == "__main__":
    main()