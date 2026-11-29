from tkinter import Tk, Label, Frame, ttk, Text, scrolledtext, messagebox, Button, filedialog, Canvas, Entry, Toplevel
from datetime import datetime, timedelta
import webbrowser
import pandas as pd # type: ignore
import os

class WelcomePage(Frame):
    def __init__(self, master, connection=None, user_email=None):
        super().__init__(master)
        self.master = master
        self.connection = connection
        self.user_email = user_email
        
        # Configure the fixed size
        self.master.geometry("800x700")
        self.master.resizable(False, False)
        
        self.master.title("Welcome Page")
        
        # Get user's department
        self.user_department = self.get_user_department()

        # Pack the frame itself so it's visible
        self.pack(fill='both', expand=True)
        
        # Configure tab style to be bigger
        self.style = ttk.Style()
        self.style.configure('TNotebook.Tab', padding=[10, 5], font=('', 10))
        
        # Create notebook (tabs container)
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill='both', expand=True, padx=0, pady=0)
        
        # Create main tabs
        self.news_tab = Frame(self.notebook)
        self.marketing_tab = Frame(self.notebook)
        self.finance_tab = Frame(self.notebook)
        self.data_governance_tab = Frame(self.notebook)
        self.dashboard_tab = Frame(self.notebook)
        self.info_tab = Frame(self.notebook)  # New tab for connection/user info
        
        # Add main tabs to notebook
        self.notebook.add(self.news_tab, text="Новости")
        self.notebook.add(self.marketing_tab, text="Marketing")
        self.notebook.add(self.finance_tab, text="Finance")
        self.notebook.add(self.data_governance_tab, text="Data Governance")
        self.notebook.add(self.dashboard_tab, text="Дашборд")
        self.notebook.add(self.info_tab, text="User Info")  # Adding the new tab

        # Create sub-tabs for News tab
        self.news_notebook = ttk.Notebook(self.news_tab)
        self.news_notebook.pack(fill='both', expand=True, padx=0, pady=0)

        # Create sub-tabs
        self.corporate_news_tab = Frame(self.news_notebook)
        self.personal_notifications_tab = Frame(self.news_notebook)

        # Add sub-tabs to news notebook
        self.news_notebook.add(self.corporate_news_tab, text="Корпоративные новости")
        self.news_notebook.add(self.personal_notifications_tab, text="Персональные уведомления")

        # Initialize table descriptions before setting up tabs
        self.table_descriptions = self.get_table_descriptions()
        
        # Setup content for sub-tabs
        self.setup_corporate_news_tab()
        self.setup_personal_notifications_tab()
        
        # Setup content for other main tabs
        self.setup_marketing_tab()
        self.setup_finance_tab()
        self.setup_data_governance_tab()
        self.setup_dashboard_tab()
        self.setup_info_tab()  # Setup the new tab
        
        # Highlight the user's department tab
        self.highlight_user_department()
        
        # Restrict access to non-department tabs
        self.restrict_department_access()

    def setup_corporate_news_tab(self):
        self.news_container = Frame(self.corporate_news_tab)
        self.news_container.pack(fill='both', expand=True)
        
        # Create scrollable frame for news
        self.news_canvas = scrolledtext.ScrolledText(self.news_container, wrap='word')
        self.news_canvas.pack(fill='both', expand=True, padx=2, pady=2)
        
        # Fetch and display news
        self.display_news()

    def setup_personal_notifications_tab(self):
        """Setup the personal notifications tab with dynamic content about reports that need upload"""
        notification_container = Frame(self.personal_notifications_tab)
        notification_container.pack(fill='both', expand=True)
        
        # Create scrollable text widget
        self.notification_text = scrolledtext.ScrolledText(notification_container, wrap='word')
        self.notification_text.pack(fill='both', expand=True, padx=2, pady=2)
        
        # Load the notifications about reports that need to be uploaded
        self.refresh_personal_notifications()
        
    def refresh_personal_notifications(self):
        """Refresh the personal notifications about reports that need to be uploaded"""
        if not hasattr(self, 'notification_text') or not self.notification_text:
            return
            
        self.notification_text.config(state='normal')
        self.notification_text.delete('1.0', 'end')
        
        # Get all reports that need to be uploaded for the user's department
        reports_to_upload = self.get_reports_to_upload()
        
        if not reports_to_upload:
            self.notification_text.insert('end', "У вас нет новых персональных уведомлений.")
        else:
            self.notification_text.insert('end', "Отчеты, требующие загрузки:\n\n", 'header')
            
            for report in reports_to_upload:
                table_name = report['table_name']
                update_frequency = report['update_frequency']
                days_overdue = report['days_overdue']
                
                message = f"• {table_name}\n"
                message += f"  Частота обновления: {update_frequency}\n"
                
                if days_overdue > 0:
                    message += f"  Просрочено на: {days_overdue} дней\n"
                
                message += "\n"
                
                self.notification_text.insert('end', message)
            
            # Add instructions
            self.notification_text.insert('end', "\nПожалуйста, загрузите эти отчеты в соответствующих вкладках.", 'footer')
        
        # Configure tags for styling
        self.notification_text.tag_configure("header", font=('', 10, 'bold'))
        self.notification_text.tag_configure("footer", foreground="blue", font=('', 9, 'italic'))
        
        self.notification_text.config(state='disabled')  # Make read-only
        
    def get_reports_to_upload(self):
        """Get list of reports that need to be uploaded based on user's department"""
        if not self.connection or not self.user_department:
            return []
            
        reports_to_upload = []
        
        # Get all report tables for the user's department
        try:
            cursor = self.connection.cursor()
            
            # Get department ID for the user's department
            cursor.execute("""
                SELECT DepartmentID FROM Dim_Department 
                WHERE DeptName = %s
            """, (self.user_department,))
            
            dept_result = cursor.fetchone()
            if not dept_result:
                return []
                
            dept_id = dept_result[0]
            
            # Get all tables for this department
            cursor.execute("""
                SELECT TableName, UpdateFrequency 
                FROM Meta_ReportTables 
                WHERE DepartmentID = %s
            """, (dept_id,))
            
            tables = cursor.fetchall()
            
            for table_name, update_frequency in tables:
                needs_update, days_overdue = self.needs_update(table_name)
                
                if needs_update:
                    reports_to_upload.append({
                        'table_name': table_name,
                        'update_frequency': update_frequency,
                        'days_overdue': days_overdue
                    })
            
            cursor.close()
            
            return reports_to_upload
            
        except Exception as e:
            print(f"Error getting reports to upload: {e}")
            return []

    def setup_marketing_tab(self):
        """Sets up the Marketing tab with Excel file upload functionality"""
        main_frame = Frame(self.marketing_tab)
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)  # Ensure frame is packed in the parent container
        
        # Create frames for the reports that fill the entire width
        top_frame = Frame(main_frame, bd=2, relief='groove')
        top_frame.pack(fill='both', expand=True, pady=(0, 10))
        
        bottom_frame = Frame(main_frame, bd=2, relief='groove')
        bottom_frame.pack(fill='both', expand=True, pady=(10, 0))
        
        # Setup the Marketing_SalesReport block using the generic function
        self.setup_excel_upload_block(
            parent_frame=top_frame,
            title="Marketing_SalesReport",
            report_key="sales",
            table_name="Marketing_SalesReport"
        )
        
        # Setup the Marketing_PlansReport block using the same generic function
        self.setup_excel_upload_block(
            parent_frame=bottom_frame,
            title="Marketing_PlansReport",
            report_key="plans",
            table_name="Marketing_PlansReport"
        )

    def setup_excel_upload_block(self, parent_frame, title, report_key, table_name):
        """Generic function to setup an Excel file upload block
        
        Parameters:
        - parent_frame: The frame to contain this upload block
        - title: Title to display for this block
        - report_key: Unique key for storing file paths and references (e.g., 'sales', 'plans')
        - table_name: Database table name where data will be uploaded
        """
        # Block title and update status frame (side by side)
        title_frame = Frame(parent_frame)
        title_frame.pack(fill='x', expand=True, pady=10, padx=10)
        
        # Store the title frame and table name for later updates
        setattr(self, f"{report_key}_title_frame", title_frame)
        setattr(self, f"{report_key}_table_name", table_name)
        
        # Block title (left side)
        Label(title_frame, text=title, font=('', 12, 'bold')).pack(side='left', anchor='w')
        
        # Check if update is needed
        needs_update_flag, days_overdue = self.needs_update(table_name)
        
        # "Need to be uploaded" status (right side)
        update_status_text = "Yes" if needs_update_flag else "No"
        update_status_color = "red" if needs_update_flag else "darkgreen"
        
        update_status_frame = Frame(title_frame)
        update_status_frame.pack(side='right', anchor='e')
        
        Label(update_status_frame, text="Need to be uploaded:", 
             font=('', 9)).pack(side='left')
        
        update_status_label = Label(update_status_frame, text=update_status_text, 
                                  font=('', 9, 'bold'), fg=update_status_color)
        update_status_label.pack(side='left', padx=(3, 0))
        
        # Store the update status label for later updates
        setattr(self, f"{report_key}_update_status_label", update_status_label)
        
        # Display update frequency if available
        update_frequency = self.table_descriptions.get(table_name, {}).get('updatefrequency', "")
        if update_frequency:
            update_freq_label = Label(parent_frame, text=f"Update frequency: {update_frequency}", 
                                    font=('', 9, 'italic'), fg="blue")
            update_freq_label.pack(anchor='w', padx=10)
        
        # Display last update time
        last_update = self.get_last_update_date(table_name)
        if last_update:
            last_update_str = last_update.strftime("%d.%m.%Y %H:%M")
            last_update_label = Label(parent_frame, text=f"Last updated: {last_update_str}", 
                                     font=('', 9), fg="darkgreen")
            last_update_label.pack(anchor='w', padx=10)
        else:
            last_update_label = Label(parent_frame, text="No previous uploads", 
                                     font=('', 9), fg="gray")
            last_update_label.pack(anchor='w', padx=10)
        
        # Store the label in an attribute named with the report_key
        setattr(self, f"{report_key}_last_update_label", last_update_label)
        
        # Display table description if available
        description = self.table_descriptions.get(table_name, {}).get('description', "")
        if description:
            description_label = Label(parent_frame, text=description, font=('', 10), wraplength=400, justify='left')
            description_label.pack(anchor='w', pady=5, padx=10)
        
        # File selection frame
        file_frame = Frame(parent_frame)
        file_frame.pack(fill='x', padx=10)
        
        # File path display
        file_path_var = ttk.Label(file_frame, text="No file selected", width=50)
        file_path_var.pack(side='left', pady=5)
        
        # Store the label in an attribute named with the report_key
        setattr(self, f"{report_key}_file_path_var", file_path_var)
        
        # Browse button
        browse_button = ttk.Button(
            file_frame,
            text="Choose Excel File",
            command=lambda rk=report_key: self.browse_excel_file(rk)
        )
        browse_button.pack(side='right', pady=5, padx=5)
        
        # Upload button frame
        upload_frame = Frame(parent_frame)
        upload_frame.pack(fill='x', padx=10, pady=10)
        
        # Status label
        status_label = Label(upload_frame, text="", fg="black")
        status_label.pack(side='left')
        setattr(self, f"{report_key}_status_label", status_label)
        
        # Upload button - ensure it has enough room and is properly packed
        upload_button = ttk.Button(
            upload_frame,
            text="Upload to Database",
            command=lambda tn=table_name, rk=report_key: self.upload_excel_to_database(tn, rk),
            state='disabled',
            width=20  # Set a fixed width to ensure visibility
        )
        upload_button.pack(side='right', padx=5)
        
        # Store the upload button reference so it can be accessed later
        setattr(self, f"{report_key}_upload_button", upload_button)

    def setup_sales_report_block(self, parent_frame):
        """This method is now deprecated, using setup_excel_upload_block instead"""
        pass
    
    def setup_plans_report_block(self, parent_frame):
        """This method is now deprecated, using setup_excel_upload_block instead"""
        pass
    
    def browse_excel_file(self, report_key):
        """Open file dialog to select an Excel file
        
        Parameters:
        - report_key: The key identifying which report this file is for
        """
        file_path = filedialog.askopenfilename(
            title=f"Select Excel file for {report_key.capitalize()} Report",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")]
        )
        
        if file_path:
            # Store the file path
            setattr(self, f"{report_key}_file_path", file_path)
            
            # Update the label with the filename
            file_path_var = getattr(self, f"{report_key}_file_path_var")
            file_path_var.config(text=os.path.basename(file_path))
            
            # Enable upload button
            upload_button = getattr(self, f"{report_key}_upload_button")
            upload_button.config(state='normal')
            
            # Update status label
            status_label = getattr(self, f"{report_key}_status_label")
            status_label.config(text="File selected. Ready to upload.", fg="blue")
    
    def upload_excel_to_database(self, table_name, report_key):
        """Upload the selected Excel file to the database
        
        Parameters:
        - table_name: The database table to upload data to
        - report_key: The key identifying which report this file is for
        """
        if not self.connection:
            messagebox.showerror("Error", "No database connection available")
            return
        
        # Get the file path and status label using the report_key
        file_path = getattr(self, f"{report_key}_file_path", None)
        status_label = getattr(self, f"{report_key}_status_label")
        
        if not file_path:
            status_label.config(text="Error: No file selected!", fg="red")
            return
        
        try:
            # Read the Excel file
            df = pd.read_excel(file_path)
            
            if df.empty:
                status_label.config(text="Error: Excel file is empty!", fg="red")
                return
            
            status_label.config(text="Processing data...", fg="blue")
            self.update_idletasks()  # Update the UI
            
            # Create cursor
            cursor = self.connection.cursor()
            
            # Get column names from dataframe
            excel_columns = df.columns.tolist()
            
            # Get the existing table columns
            cursor.execute(f"""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = '{table_name.lower()}'
            """)
            db_columns = [col[0].lower() for col in cursor.fetchall()]  # Convert to lowercase for case-insensitive matching
            
            if not db_columns:
                status_label.config(text=f"Error: Table {table_name} not found in database!", fg="red")
                cursor.close()
                return
            
            # Special handling for specific tables - check for exact column match
            if table_name in ["Marketing_SalesReport", "Marketing_PlansReport", 
                             "Finance_ProfitReport", "Finance_PlansReport",
                             "DG_IncidentsReport", "DG_QualityReport"]:
                # Get primary key column name based on table
                primary_key_col = ""
                if table_name == "Marketing_SalesReport":
                    primary_key_col = "salesreportid"
                elif table_name == "Marketing_PlansReport":
                    primary_key_col = "plansreportid"
                elif table_name == "Finance_ProfitReport":
                    primary_key_col = "profitreportid"
                elif table_name == "Finance_PlansReport":
                    primary_key_col = "financeplansid"
                elif table_name == "DG_IncidentsReport":
                    primary_key_col = "incidentid"
                elif table_name == "DG_QualityReport":
                    primary_key_col = "qualityreportid"
                
                # Check if Excel columns match database columns (case insensitive)
                excel_cols_lower = [col.lower() for col in excel_columns]
                db_cols_needed = [col.lower() for col in db_columns if col.lower() != primary_key_col]  # Exclude primary key
                
                # Check for missing columns in Excel file
                missing_columns = [col for col in db_cols_needed if col not in excel_cols_lower]
                
                # Check for extra columns in Excel file
                extra_columns = [col for col in excel_cols_lower if col not in map(str.lower, db_columns)]
                
                if missing_columns or extra_columns:
                    error_message = f"Your Excel file columns don't match the required format for {table_name}.\n\n"
                    
                    if missing_columns:
                        error_message += f"Missing columns: {', '.join(missing_columns)}\n\n"
                    
                    if extra_columns:
                        error_message += f"Extra columns that aren't in the database: {', '.join(extra_columns)}\n\n"
                    
                    error_message += f"Please modify your Excel file to include exactly these columns:\n{', '.join(db_cols_needed)}"
                    
                    status_label.config(text="Error: Columns don't match database schema", fg="red")
                    messagebox.showerror("Column Mismatch", error_message)
                    cursor.close()
                    return
            
            # Find matching columns between Excel and database (case-insensitive)
            common_columns = []
            unmapped_excel_columns = []
            
            for excel_col in excel_columns:
                if (excel_col.lower() in db_columns):
                    common_columns.append((excel_col, db_columns[db_columns.index(excel_col.lower())]))
                else:
                    unmapped_excel_columns.append(excel_col)
            
            if not common_columns:
                status_label.config(text="Error: No matching columns found between Excel and database!", fg="red")
                
                # Show which columns are in Excel vs database for debugging
                excel_cols_str = ", ".join(excel_columns)
                db_cols_str = ", ".join(db_columns)
                error_message = f"Excel columns: {excel_cols_str}\n\nDatabase columns: {db_cols_str}"
                messagebox.showerror("Column Mismatch", error_message)
                
                cursor.close()
                return
                
            # Show warning if some columns won't be imported
            if unmapped_excel_columns and table_name not in ["Marketing_SalesReport", "Marketing_PlansReport", 
                                                           "Finance_ProfitReport", "Finance_PlansReport",
                                                           "DG_IncidentsReport", "DG_QualityReport"]:
                unmapped_cols = ", ".join(unmapped_excel_columns)
                messagebox.showwarning(
                    "Column Mismatch", 
                    f"The following columns from your Excel file don't match any columns in the database and will be skipped:\n\n{unmapped_cols}"
                )
            
            # Always use append mode
            append_mode = True
            
            # Insert rows
            rows_inserted = 0
            rows_skipped = 0
            
            for _, row in df.iterrows():
                # Prepare values and column names for matching columns
                insert_values = []
                db_column_names = []
                
                for excel_col, db_col in common_columns:
                    val = row[excel_col]
                    
                    # Convert NumPy data types to standard Python types to prevent database errors
                    if pd.isna(val):
                        val = None
                    elif hasattr(val, 'item'):  # Check if it's a NumPy type that needs conversion
                        try:
                            val = val.item()  # Convert NumPy scalar to native Python type
                        except:
                            # If conversion fails, try string conversion as a fallback
                            val = str(val)
                    
                    insert_values.append(val)
                    db_column_names.append(f'"{db_col}"')
                
                if not insert_values:  # Skip if no valid columns to insert
                    continue
                
                # Check for duplicate in append mode
                if append_mode:
                    # Build a dynamic WHERE clause to check for duplicates based on key columns
                    # This is a simplified approach - ideally we would use the primary key
                    # For simplicity, we'll check if all columns match
                    where_conditions = []
                    check_values = []
                    
                    for i, (excel_col, db_col) in enumerate(common_columns):
                        val = insert_values[i]
                        if val is None:
                            where_conditions.append(f'"{db_col}" IS NULL')
                        else:
                            where_conditions.append(f'"{db_col}" = %s')
                            check_values.append(val)
                    
                    where_clause = " AND ".join(where_conditions)
                    check_query = f'SELECT COUNT(*) FROM {table_name} WHERE {where_clause}'
                    
                    # Execute the check query if we have conditions
                    if where_conditions:
                        try:
                            cursor.execute(check_query, check_values)
                            if cursor.fetchone()[0] > 0:
                                rows_skipped += 1
                                continue  # Skip this row as it's a duplicate
                        except Exception as e:
                            # If there's an error with the check query, log it and continue with the insert
                            print(f"Error checking for duplicates: {e}")
                
                # Prepare SQL statement
                placeholders = ', '.join(['%s'] * len(insert_values))
                column_names_str = ', '.join(db_column_names)
                
                insert_query = f'INSERT INTO {table_name} ({column_names_str}) VALUES ({placeholders})'
                cursor.execute(insert_query, insert_values)
                rows_inserted += 1
            
            # If the table is Marketing_SalesReport, add data to ResultMart
            if table_name == "Marketing_SalesReport":
                self.populate_resultmart_from_marketing_sales(cursor)
            
            # If the table is Marketing_PlansReport, add data to ResultMart
            elif table_name == "Marketing_PlansReport":
                self.populate_resultmart_from_marketing_plans(cursor)
            
            # If the table is Finance_ProfitReport, add data to ResultMart
            elif table_name == "Finance_ProfitReport":
                self.populate_resultmart_from_finance_profit(cursor)
            
            # If the table is Finance_PlansReport, add data to ResultMart
            elif table_name == "Finance_PlansReport":
                self.populate_resultmart_from_finance_plans(cursor)
            
            # If the table is DG_IncidentsReport, add data to ResultMart
            elif table_name == "DG_IncidentsReport":
                self.populate_resultmart_from_dg_incidents(cursor)
            
            # If the table is DG_QualityReport, add data to ResultMart
            elif table_name == "DG_QualityReport":
                self.populate_resultmart_from_dg_quality(cursor)
            
            # Log this update in the UpdateLog table
            self.log_table_update(cursor, table_name)
            
            # Commit the transaction
            self.connection.commit()
            
            # Show success message with matched columns info
            if rows_skipped > 0:
                status_label.config(
                    text=f"Success! {rows_inserted} rows added, {rows_skipped} duplicates skipped.",
                    fg="green"
                )
            else:
                status_label.config(
                    text=f"Success! {rows_inserted} rows added to {table_name}",
                    fg="green"
                )
                
            # Update the last update time label immediately
            self.update_last_update_label(table_name)
            
            # Update the upload status indicator
            self.update_upload_status(table_name)
            
            # Refresh the personal notifications to remove this table from the list
            self.refresh_personal_notifications()
            
        except Exception as e:
            # Show error message
            error_msg = str(e)
            status_label.config(text=f"Error: {error_msg[:50]}...", fg="red")
            messagebox.showerror("Error", f"Failed to upload data: {error_msg}")
            
            # For column doesn't exist errors, show helpful message
            if "column" in error_msg.lower() and "doesn't exist" in error_msg.lower():
                column_name = error_msg.split('"')[1] if '"' in error_msg else "Unknown"
                messagebox.showinfo(
                    "Column Mismatch", 
                    f"The column '{column_name}' in your Excel file doesn't exist in the database table.\n\n"
                    "Please make sure your Excel columns match exactly with the database column names (case-sensitive)."
                )
        finally:
            if cursor:
                cursor.close()
    
    def setup_finance_tab(self):
        """Sets up the Finance tab with Excel file upload functionality"""
        main_frame = Frame(self.finance_tab)
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Title at the top
        Label(main_frame, text="Finance Data Import", font=('', 14, 'bold')).pack(pady=(0, 20))
        
        # Create frames for different reports
        revenue_frame = Frame(main_frame, bd=2, relief='groove')
        revenue_frame.pack(fill='both', expand=True, pady=(0, 10))
        
        expenses_frame = Frame(main_frame, bd=2, relief='groove')
        expenses_frame.pack(fill='both', expand=True, pady=(10, 0))
        
        # Setup blocks using our generic function - Updated table names
        self.setup_excel_upload_block(
            parent_frame=revenue_frame,
            title="Finance_ProfitReport",
            report_key="revenue",
            table_name="Finance_ProfitReport"
        )
        
        self.setup_excel_upload_block(
            parent_frame=expenses_frame,
            title="Finance_PlansReport",
            report_key="expenses",
            table_name="Finance_PlansReport"
        )
    
    def setup_data_governance_tab(self):
        """Sets up the Data Governance tab with Excel file upload functionality"""
        main_frame = Frame(self.data_governance_tab)
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Title at the top
        Label(main_frame, text="Data Governance Reports", font=('', 14, 'bold')).pack(pady=(0, 20))
        
        # Create frames for different reports
        compliance_frame = Frame(main_frame, bd=2, relief='groove')
        compliance_frame.pack(fill='both', expand=True, pady=(0, 10))
        
        quality_frame = Frame(main_frame, bd=2, relief='groove')
        quality_frame.pack(fill='both', expand=True, pady=(10, 0))
        
        # Setup blocks using our generic function - Updated table names
        self.setup_excel_upload_block(
            parent_frame=compliance_frame,
            title="DG_IncidentsReport",
            report_key="compliance",
            table_name="DG_IncidentsReport"
        )
        
        self.setup_excel_upload_block(
            parent_frame=quality_frame,
            title="DG_QualityReport",
            report_key="quality",
            table_name="DG_QualityReport"
        )
    
    def setup_dashboard_tab(self):
        dashboard_link = "http://localhost:8088/superset/dashboard/p/rWgxjvxEnAN/"
        
        Label(self.dashboard_tab, text="Click below to access the dashboard:").pack(pady=10)
        
        # Removed the old button here
        
        # Add Superset logo image below the button
        try:
            from PIL import Image, ImageTk
            import os
            
            # Path to the logo
            logo_path = r".\Superset_logo.svg.png"
            
            if os.path.exists(logo_path):
                # Open the image using PIL
                original_image = Image.open(logo_path)
                
                # Calculate new dimensions while maintaining aspect ratio
                # Width should be around 300-400 pixels for good display in the app
                target_width = 350
                w_percent = target_width / float(original_image.width)
                target_height = int(float(original_image.height) * w_percent)
                
                # Resize the image
                resized_image = original_image.resize((target_width, target_height), Image.LANCZOS)
                
                # Convert to PhotoImage for Tkinter
                logo_image = ImageTk.PhotoImage(resized_image)
                
                # Store reference to prevent garbage collection
                self.dashboard_logo = logo_image
                
                # Create label for image
                logo_label = Label(self.dashboard_tab, image=self.dashboard_logo)
                logo_label.pack(pady=10)
                
                # Add a caption under the logo
                caption_label = Label(self.dashboard_tab, text="Apache Superset Dashboard", font=('', 9, 'italic'), fg="gray")
                caption_label.pack()
                
                # Add large blue button with black text below the logo
                dashboard_button = Button(
                    self.dashboard_tab,
                    text="GO TO DASHBOARD",
                    command=lambda: self.open_url(dashboard_link),
                    bg="#007BFF",  # Blue background
                    fg="black",    # Black text
                    font=('', 12, 'bold'),
                    padx=20,
                    pady=10,
                    relief="raised",
                    borderwidth=2
                )
                dashboard_button.pack(pady=20)
                
            else:
                Label(self.dashboard_tab, text="Logo image not found", fg="red").pack(pady=10)
                
        except ImportError:
            # If PIL is not available, show a message instead
            Label(self.dashboard_tab, text="Install PIL/Pillow to display the dashboard logo", fg="orange").pack(pady=10)
        except Exception as e:
            # Handle any other errors
            Label(self.dashboard_tab, text=f"Error loading logo: {e}", fg="red").pack(pady=10)
    
    def setup_info_tab(self):
        # Create container frame
        info_frame = Frame(self.info_tab)
        info_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Header frame with title and quit button
        header_frame = Frame(info_frame)
        header_frame.pack(fill='x', expand=False)
        
        # Title on left
        Label(header_frame, text="Connection & User Information", font=('', 14, 'bold')).pack(side='left', anchor='w')
        
        # Red quit button with black text on right
        quit_button = Button(
            header_frame,
            text="Quit",
            command=self.go_back_to_login,
            bg="red",
            fg="black",
            font=('', 10, 'bold')
        )
        quit_button.pack(side='right', anchor='e')
        
        # Add some spacing
        ttk.Separator(info_frame, orient='horizontal').pack(fill='x', pady=10)
        
        # User Information Section
        Label(info_frame, text="User Information", font=('', 12, 'bold')).pack(anchor='w', pady=(0, 10))
        
        # Email info
        user_email_frame = Frame(info_frame)
        user_email_frame.pack(fill='x', pady=5)
        Label(user_email_frame, text="Email:", width=15, anchor='w', font=('', 10, 'bold')).pack(side='left')
        Label(user_email_frame, text=self.user_email or "Not available").pack(side='left')
        
        # Department info
        user_dept_frame = Frame(info_frame)
        user_dept_frame.pack(fill='x', pady=5)
        Label(user_dept_frame, text="Department:", width=15, anchor='w', font=('', 10, 'bold')).pack(side='left')
        Label(user_dept_frame, text=self.user_department or "Not available").pack(side='left')
        
        # Get additional user info if available
        user_info = self.get_user_info()
        
        if user_info:
            # Username info
            full_name_frame = Frame(info_frame)
            full_name_frame.pack(fill='x', pady=5)
            Label(full_name_frame, text="Username:", width=15, anchor='w', font=('', 10, 'bold')).pack(side='left')
            Label(full_name_frame, text=user_info.get('full_name', "Not available")).pack(side='left')
            
            # Role info
            role_frame = Frame(info_frame)
            role_frame.pack(fill='x', pady=5)
            Label(role_frame, text="Role:", width=15, anchor='w', font=('', 10, 'bold')).pack(side='left')
            Label(role_frame, text=user_info.get('role', "Not available")).pack(side='left')
        
        # Add tech support button
        tech_support_frame = Frame(info_frame)
        tech_support_frame.pack(fill='x', pady=10)
        
        tech_support_button = ttk.Button(
            tech_support_frame,
            text="Написать в техподдержку",
            command=self.open_tech_support_window
        )
        tech_support_button.pack(side='left', padx=10)
        
        # Separator
        ttk.Separator(info_frame, orient='horizontal').pack(fill='x', pady=20)
        
        # Database Connection Section
        # Header frame with section title only (removed refresh button)
        db_header_frame = Frame(info_frame)
        db_header_frame.pack(fill='x', expand=False)
        
        # Section title on left
        Label(db_header_frame, text="Database Connection", font=('', 12, 'bold')).pack(side='left', anchor='w')
        
        # Connection status
        conn_status_frame = Frame(info_frame)
        conn_status_frame.pack(fill='x', pady=5)
        Label(conn_status_frame, text="Status:", width=15, anchor='w', font=('', 10, 'bold')).pack(side='left')
        
        status_text = "Connected" if self.connection else "Not Connected"
        status_color = "green" if self.connection else "red"
        self.status_label = Label(conn_status_frame, text=status_text, fg=status_color)
        self.status_label.pack(side='left')
        
        # Database info if connected
        if self.connection:
            try:
                db_info = self.get_db_info()
                
                # Database name
                db_name_frame = Frame(info_frame)
                db_name_frame.pack(fill='x', pady=5)
                Label(db_name_frame, text="Database:", width=15, anchor='w', font=('', 10, 'bold')).pack(side='left')
                Label(db_name_frame, text=db_info.get('db_name', "Unknown")).pack(side='left')
                
            except Exception as e:
                error_frame = Frame(info_frame)
                error_frame.pack(fill='x', pady=5)
                Label(error_frame, text="Error:", width=15, anchor='w', font=('', 10, 'bold')).pack(side='left')
                Label(error_frame, text=str(e), fg="red").pack(side='left')
                
        # Add buttons at the bottom
        buttons_frame = Frame(info_frame)
        buttons_frame.pack(fill='x', pady=20)
        
        # Refresh button
        refresh_button = ttk.Button(
            buttons_frame,
            text="Refresh Connection",
            command=self.refresh_connection
        )
        refresh_button.pack(side='left', padx=10)
        
        # Quit button
        quit_button = ttk.Button(
            buttons_frame,
            text="Quit Application",
            command=self.quit_application
        )
        quit_button.pack(side='right', padx=10)
    
    def get_user_info(self):
        """Retrieve additional user information from the database"""
        if not self.connection or not self.user_email:
            return None
            
        try:
            cursor = self.connection.cursor()
            query = """
                SELECT username, role
                FROM App_users 
                WHERE email = %s
            """
            cursor.execute(query, (self.user_email,))
            result = cursor.fetchone()
            cursor.close()
            
            if not result:
                return None
                
            return {
                'full_name': result[0],
                'role': result[1]
            }
            
        except Exception as e:
            print(f"Error retrieving user information: {e}")
            return None
    
    def get_db_info(self):
        """Retrieve database connection information"""
        if not self.connection:
            return None
            
        try:
            cursor = self.connection.cursor()
            
            # Get database name
            cursor.execute("SELECT current_database()")
            db_name = cursor.fetchone()[0]
            
            cursor.close()
            
            return {
                'db_name': db_name
            }
            
        except Exception as e:
            print(f"Error retrieving database information: {e}")
            return {
                'db_name': "Unknown"
            }
    
    def open_url(self, url):
        try:
            webbrowser.open_new(url)
        except Exception as e:
            messagebox.showerror("Error", f"Could not open URL: {e}")
    
    def get_user_department(self):
        if not self.connection or not self.user_email:
            return None
        
        try:
            cursor = self.connection.cursor()
            # First get the departmentid from app_users
            query = """
                SELECT departmentid FROM App_users WHERE email = %s
            """
            cursor.execute(query, (self.user_email,))
            result = cursor.fetchone()
            
            if not result:
                return None
                
            department_id = result[0]
            
            # Now get the department name from dim_department
            query = """
                SELECT deptname FROM dim_department WHERE departmentid = %s
            """
            cursor.execute(query, (department_id,))
            result = cursor.fetchone()
            
            cursor.close()
            
            if not result:
                return None
            
            return result[0]
            
        except Exception as e:
            print(f"Error retrieving user department: {e}")
            return None
    
    def highlight_user_department(self):
        if not self.user_department:
            return
            
        # Map department names to tab indices
        dept_to_tab = {
            "Marketing": 1,  # index of marketing_tab
            "Finance": 2,    # index of finance_tab
            "Data Governance": 3  # index of data_governance_tab
        }
        
        # Check if user's department matches any tab
        if self.user_department in dept_to_tab:
            tab_index = dept_to_tab[self.user_department]
            
            # Get the tab widget
            tab_id = self.notebook.tabs()[tab_index]
            
            # Configure tab color - fixing the style issue by using tag_configure
            style = ttk.Style()
            style.configure('TNotebook.Tab', background="lightgray", padding=[10, 5], font=('', 10))
            # Use foreground instead of style parameter
            self.notebook.tab(tab_id, text=f"★ {self.user_department} ★")
    
    def restrict_department_access(self):
        if not self.user_department:
            return
            
        # Map department names to tab indices
        dept_to_tab = {
            "Marketing": 1,  # index of marketing_tab
            "Finance": 2,    # index of finance_tab
            "Data Governance": 3  # index of data_governance_tab
        }
        
        # News, Dashboard and User Info tabs are always accessible
        allowed_tabs = [0, 4, 5]  # Added index 5 for the info tab
        
        # Add user's department tab to allowed tabs if applicable
        if self.user_department in dept_to_tab:
            allowed_tabs.append(dept_to_tab[self.user_department])
        
        # Disable tabs that are not allowed
        for i in range(self.notebook.index("end")):
            if i not in allowed_tabs:
                self.notebook.tab(i, state="disabled")
    
    def display_news(self):
        if not self.connection:
            self.news_canvas.insert('end', "No database connection available.")
            return
        
        try:
            cursor = self.connection.cursor()
            query = """
                SELECT NewsID, Title, NewsText, CreatedAt, IsCritical
                FROM system_news
                ORDER BY CreatedAt DESC
            """
            cursor.execute(query)
            news_items = cursor.fetchall()
            cursor.close()
            
            if not news_items:
                self.news_canvas.insert('end', "No news available.")
                return
            
            self.news_canvas.config(state='normal')
            self.news_canvas.delete('1.0', 'end')
            
            for news in news_items:
                news_id, title, text, created_at, is_critical = news
                
                # Apply encoding conversion to handle character encoding issues
                try:
                    encoded_text = text.encode('utf-8').decode('utf-8')
                except Exception as e:
                    encoded_text = text
                    print(f"Error encoding news text: {e}")
                
                # Apply encoding to title as well
                try:
                    encoded_title = title.encode('utf-8').decode('utf-8')
                except Exception as e:
                    encoded_title = title
                    print(f"Error encoding news title: {e}")
                
                # Format the date
                date_str = created_at.strftime("%d.%m.%Y %H:%M")
                
                # Get preview of news text (first few words)
                preview = encoded_text[:50] + "..." if len(encoded_text) > 50 else encoded_text
                
                # Insert title with red color for critical news
                if (is_critical):
                    self.news_canvas.insert('end', "", "normal")
                    self.news_canvas.insert('end', encoded_title, "critical")
                    self.news_canvas.insert('end', "\n")
                else:
                    self.news_canvas.insert('end', f"{encoded_title}\n")
                
                # Add preview and date
                self.news_canvas.insert('end', f"{preview}\n{date_str}\n\n")
                
                # Add a separator
                self.news_canvas.insert('end', "-" * 40 + "\n\n")
            
            # Configure tags for color
            self.news_canvas.tag_configure("critical", foreground="red")
            self.news_canvas.tag_configure("normal", foreground="black")
            
            self.news_canvas.config(state='disabled')  # Make read-only
            
        except Exception as e:
            self.news_canvas.insert('end', f"Error loading news: {e}")

    def save_news_to_database(self):
        if not self.connection:
            messagebox.showerror("Error", "No database connection available")
            return
            
        # Get the title and description from the entry fields
        title = self.news_title_entry.get("1.0", "end-1c").strip()
        description = self.news_description_entry.get("1.0", "end-1c").strip()
        
        # Check if both fields are filled
        if not title:
            messagebox.showerror("Error", "Please enter a news title")
            return
            
        if not description:
            messagebox.showerror("Error", "Please enter a news description")
            return
        
        # Check if critical checkbox is selected
        is_critical = '!selected' not in self.is_critical_var.state()
        
        try:
            cursor = self.connection.cursor()
            
            # Insert into system_news table
            query = """
                INSERT INTO system_news (Title, NewsText, CreatedAt, IsCritical)
                VALUES (%s, %s, %s, %s)
            """
            current_time = datetime.now()
            cursor.execute(query, (title, description, current_time, is_critical))
            
            # Commit the transaction
            self.connection.commit()
            cursor.close()
            
            # Clear the form fields
            self.news_title_entry.delete("1.0", "end")
            self.news_description_entry.delete("1.0", "end")
            self.is_critical_var.state(['!selected'])
            
            # Show success message
            self.status_label.config(text="News added successfully!", fg="green")
            
            # Refresh the news tab to show the new entry
            self.display_news()
            
            # Switch to news tab to show the new entry
            self.notebook.select(0)  # Select the news tab
            self.news_notebook.select(0)  # Select the corporate news sub-tab
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save news: {e}")
            self.status_label.config(text=f"Error: {e}", fg="red")

    def refresh_connection(self):
        """Refresh the database connection and update all tabs with latest information"""
        try:
            # Check current connection
            if self.connection:
                try:
                    # Test connection by executing a simple query
                    cursor = self.connection.cursor()
                    cursor.execute("SELECT 1")
                    cursor.close()
                    
                    # If that worked, connection is still good
                    messagebox.showinfo("Connection Status", "Database connection is active and working properly.")
                except Exception:
                    # Connection is broken, try to reconnect (this would need implementation)
                    messagebox.showwarning("Connection Status", "Database connection was lost. Please restart the application.")
                    return
            else:
                messagebox.showwarning("Connection Status", "No database connection available. Please restart the application.")
                return
                
            # Update all tabs with fresh data
            self.display_news()  # Refresh news tab
            
            # Update connection info on info tab
            self.setup_info_tab()
            
            messagebox.showinfo("Success", "All data has been refreshed successfully!")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to refresh connection: {e}")
    
    def quit_application(self):
        """Close the database connection and exit the application"""
        if messagebox.askyesno("Quit", "Are you sure you want to quit the application?"):
            try:
                # Close database connection if active
                if self.connection:
                    self.connection.close()
                    print("Database connection closed.")
                
                # Destroy the main window
                self.master.destroy()
                
            except Exception as e:
                messagebox.showerror("Error", f"Error closing application: {e}")
                # Force quit anyway
                self.master.destroy()

    def go_back_to_login(self):
        """Return to the database connection page without closing the application"""
        if messagebox.askyesno("Return to Login", "Are you sure you want to return to the login page?"):
            try:
                # Close the current database connection if active
                if self.connection:
                    self.connection.close()
                    print("Database connection closed.")
                
                # Destroy current window
                self.master.destroy()
                
                # Import the show_login_page function from login_page module
                from login_page import show_login_page
                
                # Show login page
                show_login_page()
                
            except Exception as e:
                messagebox.showerror("Error", f"Error returning to login: {e}")
                print(f"Error details: {e}")  # Add this for debugging

    def get_table_descriptions(self):
        """Fetch table descriptions from meta_reporttables table"""
        descriptions = {}
        
        if not self.connection:
            return descriptions
            
        try:
            cursor = self.connection.cursor()
            query = """
                SELECT tablename, tabledescription, updatefrequency 
                FROM meta_reporttables
            """
            cursor.execute(query)
            results = cursor.fetchall()
            cursor.close()
            
            for tablename, description, updatefrequency in results:
                descriptions[tablename] = {
                    'description': description,
                    'updatefrequency': updatefrequency
                }
                
            return descriptions
            
        except Exception as e:
            print(f"Error fetching table descriptions: {e}")
            return descriptions
            
    def get_last_update_date(self, table_name):
        """Get the last update date for a specific table from UpdateLog"""
        if not self.connection:
            return None
            
        try:
            cursor = self.connection.cursor()
            query = """
                SELECT MAX(CreatedAt) 
                FROM UpdateLog 
                WHERE TableName = %s
            """
            cursor.execute(query, (table_name,))
            result = cursor.fetchone()
            cursor.close()
            
            if result and result[0]:
                return result[0]
            else:
                return None
                
        except Exception as e:
            print(f"Error fetching last update date: {e}")
            return None

    def update_last_update_label(self, table_name):
        """Update the last update label only for the specific table that was updated"""
        last_update = self.get_last_update_date(table_name)
        if last_update:
            last_update_str = last_update.strftime("%d.%m.%Y %H:%M")
            # Find the correct report_key for this table_name
            for report_key in ['sales', 'plans', 'revenue', 'expenses', 'compliance', 'quality']:
                # Check if this report_key corresponds to the table_name that was updated
                if hasattr(self, f"{report_key}_table_name") and getattr(self, f"{report_key}_table_name") == table_name:
                    # Update only this specific report's last update label
                    last_update_label = getattr(self, f"{report_key}_last_update_label", None)
                    if last_update_label:
                        last_update_label.config(text=f"Last updated: {last_update_str}", fg="darkgreen")

    def needs_update(self, table_name):
        """
        Determine if a report needs to be uploaded based on update frequency and last upload date
        
        Parameters:
        - table_name: The database table name to check
        
        Returns:
        - tuple of (needs_update, days_overdue): 
          - needs_update is True if update is needed, False otherwise
          - days_overdue is number of days since update was due (negative means days remaining)
        """
        if not self.connection:
            return False, 0
        
        # Get the update frequency from table_descriptions
        update_frequency = self.table_descriptions.get(table_name, {}).get('updatefrequency', "")
        if not update_frequency:
            return False, 0  # No update frequency specified
        
        # Get the last update date
        last_update = self.get_last_update_date(table_name)
        if not last_update:
            return True, 999  # No previous uploads, definitely needs update
        
        # Calculate days since last update
        current_date = datetime.now().date()
        last_update_date = last_update.date()
        days_since_update = (current_date - last_update_date).days
        
        # Determine threshold based on frequency
        if update_frequency == "Ежедневно":  # Daily
            threshold = 1
        elif update_frequency == "Еженедельно":  # Weekly
            threshold = 7
        elif update_frequency == "Ежемесячно":  # Monthly
            threshold = 30
        elif update_frequency == "Ежеквартально":  # Quarterly
            threshold = 90
        else:
            threshold = 999  # Unknown frequency, assume needs update
            
        # Calculate days overdue (negative means days remaining until update needed)
        days_overdue = days_since_update - threshold
        
        # Return whether update is needed and how many days overdue
        return days_since_update >= threshold, days_overdue

    def update_upload_status(self, table_name):
        """Update the 'Need to be uploaded' status for a specific table"""
        # Find the frame containing this table
        for report_key in ['sales', 'plans', 'revenue', 'expenses', 'compliance', 'quality']:
            # Try to find the title frame for this report
            title_frame_name = f"{report_key}_title_frame"
            if hasattr(self, title_frame_name):
                title_frame = getattr(self, title_frame_name)
                # Check if this is the right table
                if hasattr(self, f"{report_key}_table_name") and getattr(self, f"{report_key}_table_name") == table_name:
                    # Find the status label
                    status_label_name = f"{report_key}_update_status_label"
                    if hasattr(self, status_label_name):
                        status_label = getattr(self, status_label_name)
                        # Check if update is needed
                        needs_update_flag, _ = self.needs_update(table_name)
                        # Update the label
                        status_text = "Yes" if needs_update_flag else "No"
                        status_color = "red" if needs_update_flag else "darkgreen"
                        status_label.config(text=status_text, fg=status_color)

    def open_tech_support_window(self):
        """Open a window to contact tech support"""
        # Create a new top-level window
        support_window = Toplevel(self.master)
        support_window.title("Связь с технической поддержкой")
        support_window.geometry("600x500")
        support_window.resizable(False, False)
        
        # Create a main frame with padding that will contain everything
        main_frame = Frame(support_window)
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Create the form layout
        # From field (user's email)
        from_label = Label(main_frame, text="От:", anchor='w')
        from_label.grid(row=0, column=0, sticky='w', pady=(0, 10))
        from_value = Label(main_frame, text=self.user_email or "", anchor='w')
        from_value.grid(row=0, column=1, sticky='w', pady=(0, 10), padx=(10, 0))
        
        # To field (tech support email)
        to_label = Label(main_frame, text="Кому:", anchor='w')
        to_label.grid(row=1, column=0, sticky='w', pady=(0, 10))
        to_value = Label(main_frame, text="marsllctechhelp@example.com", anchor='w')
        to_value.grid(row=1, column=1, sticky='w', pady=(0, 10), padx=(10, 0))
        
        # Subject field
        subject_label = Label(main_frame, text="Тема:", anchor='w')
        subject_label.grid(row=2, column=0, sticky='w', pady=(0, 10))
        subject_entry = Entry(main_frame, width=50)
        subject_entry.grid(row=2, column=1, sticky='we', pady=(0, 10), padx=(10, 0))
        
        # Message field label
        message_label = Label(main_frame, text="Сообщение:", anchor='nw')
        message_label.grid(row=3, column=0, sticky='nw', pady=(0, 10))
        
        # Text area with scrollbar for message
        text_frame = Frame(main_frame)
        text_frame.grid(row=3, column=1, sticky='nsew', pady=(0, 10), padx=(10, 0))
        
        scrollbar = ttk.Scrollbar(text_frame)
        scrollbar.pack(side='right', fill='y')
        
        message_text = Text(text_frame, height=15, width=45, yscrollcommand=scrollbar.set)
        message_text.pack(side='left', fill='both', expand=True)
        scrollbar.config(command=message_text.yview)
        
        # Configure the grid to expand properly
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(3, weight=1)
        
        # Button frame
        button_frame = Frame(main_frame)
        button_frame.grid(row=4, column=0, columnspan=2, sticky='ew', pady=(20, 0))
        
        # Add buttons
        cancel_button = ttk.Button(
            button_frame, 
            text="Отменить",
            command=support_window.destroy,
            width=15
        )
        cancel_button.pack(side='left', padx=(0, 10))
        
        # Define the send function
        def send_message():
            if not subject_entry.get().strip():
                messagebox.showwarning("Предупреждение", "Пожалуйста, укажите тему сообщения")
                return
                
            if not message_text.get("1.0", "end-1c").strip():
                messagebox.showwarning("Предупреждение", "Пожалуйста, введите текст сообщения")
                return
            
            # Get the values for database insert
            user_email = self.user_email
            title = subject_entry.get().strip()
            description = message_text.get("1.0", "end-1c").strip()
            
            try:
                # Insert into AppIncident table
                cursor = self.connection.cursor()
                query = """
                    INSERT INTO AppIncident (UserEmail, Title, Description)
                    VALUES (%s, %s, %s)
                """
                cursor.execute(query, (user_email, title, description))
                self.connection.commit()
                cursor.close()
                
                # Show success message
                messagebox.showinfo("Успех", "Сообщение успешно отправлено в техническую поддержку")
                support_window.destroy()
                
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось отправить сообщение: {e}")
        
        # Send button
        send_button = ttk.Button(
            button_frame, 
            text="Отправить",
            command=send_message,
            width=15
        )
        send_button.pack(side='right')
        
        # Center the window and wait for it to be closed
        support_window.update_idletasks()
        width = support_window.winfo_width()
        height = support_window.winfo_height()
        x = (support_window.winfo_screenwidth() // 2) - (width // 2)
        y = (support_window.winfo_screenheight() // 2) - (height // 2)
        support_window.geometry('{}x{}+{}+{}'.format(width, height, x, y))
        
        # Make it modal
        support_window.transient(self.master)
        support_window.grab_set()
        subject_entry.focus_set()
        
        # Wait for this window to be closed
        self.master.wait_window(support_window)

    def populate_resultmart_from_marketing_sales(self, cursor):
        """
        Populate the ResultMart table with data from Marketing_SalesReport
        
        Parameters:
        - cursor: The database cursor
        """
        try:
            # Get data from Marketing_SalesReport with all the columns we need and join with dimension tables
            cursor.execute("""
                SELECT 
                    msr.SalesReportID,
                    msr.ReportDate,
                    c.CampaignName,
                    r.RegionName,
                    msr.LeadsGenerated,
                    msr.Conversions,
                    msr.Revenue,
                    msr.Cost,
                    d.DeptName
                FROM 
                    Marketing_SalesReport msr
                JOIN Dim_Campaign c ON msr.CampaignID = c.CampaignID
                JOIN Dim_Region r ON msr.RegionID = r.RegionID
                JOIN Dim_Department d ON d.DepartmentID = 1
            """)
            
            sales_data = cursor.fetchall()
            
            if not sales_data:
                print("No data found in Marketing_SalesReport to transfer to ResultMart")
                return

            # For each row in the sales report, we need to create entries in the ResultMart
            for record in sales_data:
                sales_id, report_date, campaign_name, region_name, leads, conversions, revenue, cost, dept_name = record
                
                # Find the appropriate Period for this report date and get StartDate and EndDate
                cursor.execute("""
                    SELECT PeriodStart, PeriodEnd
                    FROM Dim_Period
                    WHERE PeriodStart <= %s AND PeriodEnd >= %s
                """, (report_date, report_date))
                period_result = cursor.fetchone()
                
                period_start = None
                period_end = None
                if period_result:
                    period_start, period_end = period_result
                
                # Get metric information from Dim_Metric
                metrics_to_insert = []
                
                # 1. LeadsGenerated
                if leads is not None:
                    cursor.execute("SELECT MetricName FROM Dim_Metric WHERE MetricName = 'LeadsGenerated'")
                    metric_result = cursor.fetchone()
                    if metric_result:
                        metrics_to_insert.append(('LeadsGenerated', leads))
                
                # 2. Revenue
                if revenue is not None:
                    cursor.execute("SELECT MetricName FROM Dim_Metric WHERE MetricName = 'Revenue'")
                    metric_result = cursor.fetchone()
                    if metric_result:
                        metrics_to_insert.append(('Revenue', revenue))
                
                # 3. ROI calculation (if we have both revenue and cost)
                if revenue is not None and cost is not None and cost != 0:
                    roi = (revenue - cost) / cost * 100  # ROI as percentage
                    cursor.execute("SELECT MetricName FROM Dim_Metric WHERE MetricName = 'ROI'")
                    metric_result = cursor.fetchone()
                    if metric_result:
                        metrics_to_insert.append(('ROI', roi))
                
                # Insert each metric as a separate row in ResultMart
                for metric_name, metric_value in metrics_to_insert:
                    # Check for duplicates using all identifying fields except FactID
                    cursor.execute("""
                        SELECT FactID FROM ResultMart
                        WHERE ReportDate = %s 
                          AND DepartmentName = %s 
                          AND MetricName = %s 
                          AND CampaignName = %s 
                          AND RegionName = %s
                          AND SourceReport = 'Marketing_SalesReport'
                          AND ABS(MetricValue - %s) < 0.001  -- Compare with small epsilon for floating point
                    """, (report_date, dept_name, metric_name, campaign_name, region_name, metric_value))
                    
                    existing_fact = cursor.fetchone()
                    
                    if existing_fact:
                        # Skip this entry as it already exists with the same values
                        print(f"Skipping duplicate entry for {metric_name} on {report_date} for {campaign_name} in {region_name}")
                        continue
                    
                    cursor.execute("""
                        INSERT INTO ResultMart 
                        (PeriodStart, PeriodEnd, ReportDate, DepartmentName, MetricName, MetricValue, CampaignName, RegionName, SourceReport)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        period_start,  # Can be NULL
                        period_end,    # Can be NULL
                        report_date, 
                        dept_name, 
                        metric_name, 
                        metric_value,
                        campaign_name,
                        region_name,
                        'Marketing_SalesReport'
                    ))
                    
            print(f"Successfully populated ResultMart from Marketing_SalesReport")
                
        except Exception as e:
            print(f"Error populating ResultMart from Marketing_SalesReport: {e}")
            # Don't re-raise the exception - we don't want to fail the whole upload if this step fails
            # Just log the error and continue

    def populate_resultmart_from_marketing_plans(self, cursor):
        """
        Populate the ResultMart table with data from Marketing_PlansReport
        
        Parameters:
        - cursor: The database cursor
        """
        try:
            # Get data from Marketing_PlansReport with all the columns we need and join with dimension tables
            cursor.execute("""
                SELECT 
                    mpr.PlansReportID,
                    p.PeriodID,
                    p.Year, 
                    p.Quarter,
                    p.PeriodStart,
                    p.PeriodEnd,
                    c.CampaignName,
                    mpr.PlannedLeads,
                    mpr.PlannedConversionRate,
                    mpr.PlannedBudget,
                    mpr.PlannedRevenue,
                    d.DeptName
                FROM 
                    Marketing_PlansReport mpr
                JOIN Dim_Campaign c ON mpr.CampaignID = c.CampaignID
                JOIN Dim_Period p ON mpr.PeriodID = p.PeriodID
                JOIN Dim_Department d ON d.DepartmentID = 1
            """)
            
            plans_data = cursor.fetchall()
            
            if not plans_data:
                print("No data found in Marketing_PlansReport to transfer to ResultMart")
                return

            # For each row in the plans report, we need to create entries in the ResultMart
            for record in plans_data:
                plan_id, period_id, year, quarter, period_start, period_end, campaign_name, planned_leads, planned_conversion_rate, planned_budget, planned_revenue, dept_name = record
                
                # Get metrics to be inserted
                metrics_to_insert = []
                
                # 1. PlannedLeads
                if planned_leads is not None:
                    metrics_to_insert.append(('LeadsGenerated', planned_leads))
                
                # 2. PlannedRevenue
                if planned_revenue is not None:
                    metrics_to_insert.append(('Revenue', planned_revenue))
                
                # Insert each metric as a separate row in ResultMart
                for metric_name, metric_value in metrics_to_insert:
                    # Check for duplicates using all relevant fields
                    cursor.execute("""
                        SELECT FactID FROM ResultMart
                        WHERE PeriodStart = %s 
                          AND PeriodEnd = %s
                          AND DepartmentName = %s 
                          AND MetricName = %s 
                          AND CampaignName = %s
                          AND SourceReport = 'Marketing_PlansReport'
                          AND ABS(MetricValue - %s) < 0.001  -- Compare with small epsilon for floating point
                    """, (period_start, period_end, dept_name, metric_name, campaign_name, metric_value))
                    
                    existing_fact = cursor.fetchone()
                    if existing_fact:
                        print(f"Skipping duplicate entry for {metric_name} in period {quarter} {year} for {campaign_name}")
                        continue
                        
                    cursor.execute("""
                        INSERT INTO ResultMart 
                        (PeriodStart, PeriodEnd, DepartmentName, MetricName, MetricValue, CampaignName, SourceReport)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """, (
                        period_start,
                        period_end,
                        dept_name, 
                        metric_name, 
                        metric_value,
                        campaign_name,
                        'Marketing_PlansReport'
                    ))
                    
            print(f"Successfully populated ResultMart from Marketing_PlansReport")
                
        except Exception as e:
            print(f"Error populating ResultMart from Marketing_PlansReport: {e}")
            # Don't re-raise the exception - we don't want to fail the whole upload if this step fails
            # Just log the error and continue

    def populate_resultmart_from_finance_profit(self, cursor):
        """
        Populate the ResultMart table with data from Finance_ProfitReport
        
        Parameters:
        - cursor: The database cursor
        """
        try:
            # Get data from Finance_ProfitReport with all the columns we need and join with dimension tables
            cursor.execute("""
                SELECT 
                    fpr.ProfitReportID,
                    p.PeriodStart,
                    p.PeriodEnd,
                    d.DeptName,
                    fpr.Revenue,
                    fpr.COGS,
                    fpr.OperatingExpenses,
                    fpr.NetProfit
                FROM 
                    Finance_ProfitReport fpr
                JOIN Dim_Period p ON fpr.PeriodID = p.PeriodID
                JOIN Dim_Department d ON fpr.DepartmentID = d.DepartmentID
            """)
            
            profit_data = cursor.fetchall()
            
            if not profit_data:
                print("No data found in Finance_ProfitReport to transfer to ResultMart")
                return

            # For each row in the profit report, we need to create entries in the ResultMart
            for record in profit_data:
                profit_id, period_start, period_end, dept_name, revenue, cogs, operating_expenses, net_profit = record
                
                # Get metric information from Dim_Metric
                metrics_to_insert = []
                
                # 1. Revenue
                if revenue is not None:
                    metrics_to_insert.append(('Revenue', revenue))
                
                # 2. COGS (Cost Of Goods Sold)
                if cogs is not None:
                    metrics_to_insert.append(('COGS', cogs))
                
                # 3. OperatingExpenses
                if operating_expenses is not None:
                    metrics_to_insert.append(('OperatingExpenses', operating_expenses))
                
                # 4. NetProfit
                if net_profit is not None:
                    metrics_to_insert.append(('NetProfit', net_profit))
                    
                # Calculate total expenses if both are available
                if cogs is not None and operating_expenses is not None:
                    total_expenses = cogs + operating_expenses
                    metrics_to_insert.append(('TotalExpenses', total_expenses))
                
                # Insert each metric as a separate row in ResultMart
                for metric_name, metric_value in metrics_to_insert:
                    # Check for duplicates using all identifying fields except FactID
                    cursor.execute("""
                        SELECT FactID FROM ResultMart
                        WHERE PeriodStart = %s 
                          AND PeriodEnd = %s
                          AND DepartmentName = %s 
                          AND MetricName = %s 
                          AND SourceReport = 'Finance_ProfitReport'
                          AND ABS(MetricValue - %s) < 0.001  -- Compare with small epsilon for floating point
                    """, (period_start, period_end, dept_name, metric_name, metric_value))
                    
                    existing_fact = cursor.fetchone()
                    if existing_fact:
                        print(f"Skipping duplicate entry for {metric_name} in period {period_start}-{period_end} for {dept_name}")
                        continue
                    
                    cursor.execute("""
                        INSERT INTO ResultMart 
                        (PeriodStart, PeriodEnd, DepartmentName, MetricName, MetricValue, SourceReport)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, (
                        period_start, 
                        period_end,
                        dept_name, 
                        metric_name, 
                        metric_value,
                        'Finance_ProfitReport'
                    ))
                    
            print(f"Successfully populated ResultMart from Finance_ProfitReport")
                
        except Exception as e:
            print(f"Error populating ResultMart from Finance_ProfitReport: {e}")
            # Don't re-raise the exception - we don't want to fail the whole upload if this step fails
            # Just log the error and continue

    def populate_resultmart_from_finance_plans(self, cursor):
        """
        Populate the ResultMart table with data from Finance_PlansReport
        
        Parameters:
        - cursor: The database cursor
        """
        try:
            # Get data from Finance_PlansReport with all the columns we need and join with dimension tables
            cursor.execute("""
                SELECT 
                    fpr.FinancePlansID,
                    p.PeriodID,
                    p.Year, 
                    p.Quarter,
                    p.PeriodStart,
                    p.PeriodEnd,
                    fpr.BudgetedRevenue,
                    fpr.BudgetedExpenses,
                    fpr.BudgetedProfit
                FROM 
                    Finance_PlansReport fpr
                JOIN Dim_Period p ON fpr.PeriodID = p.PeriodID
                JOIN Dim_Department d ON d.DepartmentID = 2  -- Finance department
            """)
            
            plans_data = cursor.fetchall()
            
            if not plans_data:
                print("No data found in Finance_PlansReport to transfer to ResultMart")
                return

            # For each row in the plans report, we need to create entries in the ResultMart
            for record in plans_data:
                finance_plans_id, period_id, year, quarter, period_start, period_end, budgeted_revenue, budgeted_expenses, budgeted_profit = record
                
                # Get metrics to be inserted
                metrics_to_insert = []
                
                # 1. BudgetedRevenue
                if budgeted_revenue is not None:
                    metrics_to_insert.append(('Revenue', budgeted_revenue))
                
                # 2. BudgetedExpenses
                if budgeted_expenses is not None:
                    metrics_to_insert.append(('Expenses', budgeted_expenses))
                
                # 3. BudgetedProfit
                if budgeted_profit is not None:
                    metrics_to_insert.append(('Profit', budgeted_profit))
                
                # Insert each metric as a separate row in ResultMart
                for metric_name, metric_value in metrics_to_insert:
                    # Check for duplicates using all identifying fields except FactID
                    cursor.execute("""
                        SELECT FactID FROM ResultMart
                        WHERE PeriodStart = %s 
                          AND PeriodEnd = %s 
                          AND DepartmentName = 'Finance'
                          AND MetricName = %s 
                          AND SourceReport = 'Finance_PlansReport'
                          AND ABS(MetricValue - %s) < 0.001  -- Compare with small epsilon for floating point
                    """, (period_start, period_end, metric_name, metric_value))
                    
                    existing_fact = cursor.fetchone()
                    if existing_fact:
                        print(f"Skipping duplicate entry for {metric_name} in period {quarter} {year}")
                        continue
                        
                    cursor.execute("""
                        INSERT INTO ResultMart 
                        (PeriodStart, PeriodEnd, DepartmentName, MetricName, MetricValue, SourceReport)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, (
                        period_start,
                        period_end,
                        'Finance',  # Hard-coded department name
                        metric_name, 
                        metric_value,
                        'Finance_PlansReport'
                    ))
                    
            print(f"Successfully populated ResultMart from Finance_PlansReport")
                
        except Exception as e:
            print(f"Error populating ResultMart from Finance_PlansReport: {e}")
            # Don't re-raise the exception - we don't want to fail the whole upload if this step fails
            # Just log the error and continue

    def populate_resultmart_from_dg_incidents(self, cursor):
        """
        Populate the ResultMart table with data from DG_IncidentsReport
        
        Parameters:
        - cursor: The database cursor
        """
        try:
            # Get data from DG_IncidentsReport with all the columns we need and join with dimension tables
            cursor.execute("""
                SELECT 
                    i.IncidentID,
                    i.IncidentDate,
                    dd.DomainName,
                    it.TypeName,
                    s.LevelName,
                    i.Impact,
                    i.ResolutionTimeHrs
                FROM 
                    DG_IncidentsReport i
                JOIN Dim_DataDomain dd ON i.DataDomainID = dd.DomainID
                JOIN Dim_IncidentType it ON i.IncidentTypeID = it.TypeID
                JOIN Dim_Severity s ON i.SeverityID = s.LevelID
                JOIN Dim_Department d ON d.DepartmentID = 3  -- Data Governance department
            """)
            
            incidents_data = cursor.fetchall()
            
            if not incidents_data:
                print("No data found in DG_IncidentsReport to transfer to ResultMart")
                return

            # For each row in the incidents report, we need to create entries in the ResultMart
            for record in incidents_data:
                incident_id, incident_date, domain_name, type_name, severity_level, impact, resolution_time = record
                
                # Find the appropriate Period for this report date and get StartDate and EndDate
                cursor.execute("""
                    SELECT PeriodStart, PeriodEnd
                    FROM Dim_Period
                    WHERE PeriodStart <= %s AND PeriodEnd >= %s
                """, (incident_date, incident_date))
                period_result = cursor.fetchone()
                
                period_start = None
                period_end = None
                if period_result:
                    period_start, period_end = period_result
                
                # Get metrics to be inserted
                metrics_to_insert = []
                
                # 1. ResolutionTimeHrs
                if resolution_time is not None:
                    metrics_to_insert.append(('ResolutionTime', resolution_time))
                
                # 2. Incident count (always 1 for each record)
                metrics_to_insert.append(('IncidentCount', 1))
                
                # Insert each metric as a separate row in ResultMart
                for metric_name, metric_value in metrics_to_insert:
                    if metric_name == 'IncidentCount':
                        # For IncidentCount, check if a record for this incident already exists by checking incident_id
                        cursor.execute("""
                            SELECT FactID FROM ResultMart
                            WHERE ReportDate = %s 
                              AND DataDomain = %s 
                              AND IncidentSeverity = %s
                              AND MetricName = %s
                              AND SourceReport = 'DG_IncidentsReport'
                        """, (incident_date, domain_name, severity_level, metric_name))
                        
                        existing_fact = cursor.fetchone()
                        if existing_fact:
                            # For incident count, we should update existing row rather than skip
                            cursor.execute("""
                                UPDATE ResultMart
                                SET MetricValue = MetricValue + 1
                                WHERE FactID = %s
                            """, (existing_fact[0],))
                            print(f"Updated existing incident count for {domain_name} on {incident_date}")
                            continue
                    else:
                        # For other metrics, check for duplicates using more fields
                        cursor.execute("""
                            SELECT FactID FROM ResultMart
                            WHERE ReportDate = %s 
                              AND DataDomain = %s 
                              AND IncidentSeverity = %s
                              AND MetricName = %s
                              AND SourceReport = 'DG_IncidentsReport'
                              AND ABS(MetricValue - %s) < 0.001
                        """, (incident_date, domain_name, severity_level, metric_name, metric_value))
                        
                        existing_fact = cursor.fetchone()
                        if existing_fact:
                            print(f"Skipping duplicate entry for {metric_name} on {incident_date} for {domain_name}")
                            continue
                    
                    # If we got here, no duplicate was found, so insert the new record
                    cursor.execute("""
                        INSERT INTO ResultMart 
                        (PeriodStart, PeriodEnd, ReportDate, DepartmentName, MetricName, MetricValue, 
                         DataDomain, IncidentSeverity, SourceReport)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        period_start,  # Can be NULL
                        period_end,    # Can be NULL
                        incident_date, 
                        'Data Governance',  # Hard-coded department name
                        metric_name, 
                        metric_value,
                        domain_name,
                        severity_level,
                        'DG_IncidentsReport'
                    ))
                    
            print(f"Successfully populated ResultMart from DG_IncidentsReport")
                
        except Exception as e:
            print(f"Error populating ResultMart from DG_IncidentsReport: {e}")
            # Don't re-raise the exception - we don't want to fail the whole upload if this step fails
            # Just log the error and continue

    def populate_resultmart_from_dg_quality(self, cursor):
        """
        Populate the ResultMart table with data from DG_QualityReport
        
        Parameters:
        - cursor: The database cursor
        """
        try:
            # Get data from DG_QualityReport with all the columns we need and join with dimension tables
            cursor.execute("""
                SELECT 
                    q.QualityReportID,
                    q.ReportDate,
                    dd.DomainName,
                    q.QualityScore,
                    q.TotalRecords,
                    q.ErrorRecords,
                    q.MissingRecords
                FROM 
                    DG_QualityReport q
                JOIN Dim_DataDomain dd ON q.DataDomainID = dd.DomainID
                JOIN Dim_Department d ON d.DepartmentID = 3  -- Data Governance department
            """)
            
            quality_data = cursor.fetchall()
            
            if not quality_data:
                print("No data found in DG_QualityReport to transfer to ResultMart")
                return

            # For each row in the quality report, we need to create entries in the ResultMart
            for record in quality_data:
                quality_id, report_date, domain_name, quality_score, total_records, error_records, missing_records = record
                
                # Find the appropriate Period for this report date and get StartDate and EndDate
                cursor.execute("""
                    SELECT PeriodStart, PeriodEnd
                    FROM Dim_Period
                    WHERE PeriodStart <= %s AND PeriodEnd >= %s
                """, (report_date, report_date))
                period_result = cursor.fetchone()
                
                period_start = None
                period_end = None
                if period_result:
                    period_start, period_end = period_result
                
                # Get metrics to be inserted
                metrics_to_insert = []
                
                # 1. QualityScore
                if quality_score is not None:
                    metrics_to_insert.append(('QualityScore', quality_score))
                
                # 2. TotalRecords
                if total_records is not None:
                    metrics_to_insert.append(('TotalRecords', total_records))
                
                # 3. ErrorRecords
                if error_records is not None:
                    metrics_to_insert.append(('ErrorRecords', error_records))
                
                # 4. MissingRecords
                if missing_records is not None:
                    metrics_to_insert.append(('MissingRecords', missing_records))
                
                # 5. ErrorRate - calculated value
                if total_records is not None and total_records > 0 and error_records is not None:
                    error_rate = (error_records / total_records) * 100
                    metrics_to_insert.append(('ErrorRate', error_rate))
                
                # Insert each metric as a separate row in ResultMart
                for metric_name, metric_value in metrics_to_insert:
                    # Check for duplicates using all identifying fields except FactID
                    cursor.execute("""
                        SELECT FactID FROM ResultMart
                        WHERE ReportDate = %s 
                          AND DataDomain = %s 
                          AND MetricName = %s 
                          AND DepartmentName = 'Data Governance'
                          AND SourceReport = 'DG_QualityReport'
                          AND ABS(MetricValue - %s) < 0.001  -- Compare with small epsilon for floating point
                    """, (report_date, domain_name, metric_name, metric_value))
                    
                    existing_fact = cursor.fetchone()
                    if existing_fact:
                        print(f"Skipping duplicate entry for {metric_name} on {report_date} for {domain_name}")
                        continue
                    
                    cursor.execute("""
                        INSERT INTO ResultMart 
                        (PeriodStart, PeriodEnd, ReportDate, DepartmentName, MetricName, MetricValue, 
                         DataDomain, SourceReport)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        period_start,  # Can be NULL
                        period_end,    # Can be NULL
                        report_date, 
                        'Data Governance',  # Hard-coded department name
                        metric_name, 
                        metric_value,
                        domain_name,
                        'DG_QualityReport'
                    ))
                    
            print(f"Successfully populated ResultMart from DG_QualityReport")
                
        except Exception as e:
            print(f"Error populating ResultMart from DG_QualityReport: {e}")
            # Don't re-raise the exception - we don't want to fail the whole upload if this step fails
            # Just log the error and continue

    def log_table_update(self, cursor, table_name):
        """Log the table update in the UpdateLog table
        
        Parameters:
        - cursor: The database cursor
        - table_name: The name of the table being updated
        """
        try:
            # Insert into UpdateLog - only use TableName and CreatedAt which exist in the table
            cursor.execute("""
                INSERT INTO UpdateLog (TableName, CreatedAt)
                VALUES (%s, %s)
            """, (
                table_name,
                datetime.now()    # Current timestamp
            ))
            
            print(f"Logged update for table {table_name}")
            
        except Exception as e:
            print(f"Error logging table update: {e}")
            # Don't re-raise the exception - we want to continue even if logging fails

def show_welcome_page(connection=None, user_email=None):
    root = Tk()
    root.title("Welcome Page")
    root.geometry("800x700")
    root.resizable(False, False)
    
    welcome_page = WelcomePage(root, connection, user_email)
    
    root.mainloop()