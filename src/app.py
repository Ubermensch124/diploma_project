from tkinter import Tk, Frame, Label, Entry, Button, messagebox
from database import user_exists, connect_to_database
from auth_page import AuthPage
from welcome_page import WelcomePage
from login_page import show_login_page

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Authentication App")
        
        # Set fixed size
        self.root.geometry("800x700")
        self.root.resizable(False, False)
        
        self.current_frame = None
        self.db_connection = None
        self.user_email = None
        self.show_auth_page()

    def show_auth_page(self):
        if self.current_frame is not None:
            self.current_frame.destroy()
        self.current_frame = AuthPage(self.root, self.on_auth_success)
        self.current_frame.pack(fill='both', expand=True)

    def on_auth_success(self, email=None):
        # Capture the database connection and user email from auth page before destroying it
        self.db_connection = self.current_frame.connection
        self.user_email = email
        
        self.current_frame.destroy()
        self.current_frame = WelcomePage(self.root, self.db_connection, self.user_email)
        self.current_frame.pack(fill='both', expand=True)

if __name__ == "__main__":
    show_login_page()
