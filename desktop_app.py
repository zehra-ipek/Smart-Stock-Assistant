"""STOKITO 2.0 desktop GUI (Tkinter), connected to existing service layer."""
import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog

from app import create_app, seed_initial_data
from config import Config
from csv_exporter import export_inventory_csv, export_sales_csv


class StokitoDesktop:
    def __init__(self, root):
        self.root = root
        self.root.title('STOKITO 2.0 | Smart Stock Assistant')
        self.root.geometry('1120x720')
        self.root.minsize(900, 600)
        self.root.configure(bg='#f3f5f9')
        # Use the persistent MySQL repository for the desktop application.
        # Ask for the MySQL password if it was not supplied through DB_PASSWORD.
        db_password = os.environ.get("DB_PASSWORD")
        if db_password is None:
            db_password = simpledialog.askstring(
                "MySQL Connection",
                "Enter the MySQL root password (leave blank only if no password is set):",
                show="*",
                parent=self.root,
            )
        if db_password is None:
            messagebox.showinfo("Connection cancelled", "MySQL connection was not started.")
            self.root.destroy()
            return

        class DesktopConfig(Config):
            DB_PASSWORD = db_password

        try:
            self.flask_app = create_app(DesktopConfig, use_memory=False)
        except Exception as exc:
            messagebox.showerror(
                "MySQL connection failed",
                f"Could not connect to the STOKITO database.\\n\\n{exc}\\n\\n"
                "Check that MySQL Server is running, the database is named "
                "'stokito_v2', and the password is correct.",
                parent=self.root,
            )
            self.root.destroy()
            return

        self.services = self.flask_app.extensions['services']
        self.repos = self.flask_app.extensions['repos']
        # Seed demo accounts/products only when the database has no owner yet.
        # This keeps the desktop GUI usable with the shared repository's MySQL app.py
        # without overwriting or replacing the team's existing app.py.
        seed_initial_data(
            self.services['auth'],
            self.services['inventory'],
            self.repos['users'],
            self.repos['products'],
        )
        self.current_user = None
        self.style = ttk.Style()
        try:
            self.style.theme_use('clam')
        except tk.TclError:
            pass
        self.style.configure('Treeview', rowheight=28, font=('Arial', 10))
        self.style.configure('Treeview.Heading', font=('Arial', 10, 'bold'))
        self.show_login()

    def clear(self):
        for child in self.root.winfo_children():
            child.destroy()

    def show_login(self):
        self.clear()
        frame = tk.Frame(self.root, bg='white', padx=42, pady=36,
                         highlightbackground='#dce2ea', highlightthickness=1)
        frame.place(relx=.5, rely=.5, anchor='center')
        tk.Label(frame, text='STOKITO 2.0', bg='white', fg='#1f3b60',
                 font=('Arial', 25, 'bold')).pack(pady=(0, 8))
        tk.Label(frame, text='Smart Stock Assistant', bg='white', fg='#687789',
                 font=('Arial', 11)).pack(pady=(0, 24))
        tk.Label(frame, text='E-posta', bg='white').pack(anchor='w')
        email = ttk.Entry(frame, width=38)
        email.insert(0, 'owner@stokito.local')
        email.pack(pady=(5, 14), ipady=5)
        tk.Label(frame, text='Şifre', bg='white').pack(anchor='w')
        password = ttk.Entry(frame, width=38, show='•')
        password.insert(0, '1234')
        password.pack(pady=(5, 20), ipady=5)
        def login(event=None):
            try:
                self.current_user = self.services['auth'].authenticate(email.get(), password.get())
                self.show_main()
            except Exception as exc:
                messagebox.showerror('Giriş başarısız', str(exc))
        ttk.Button(frame, text='Giriş Yap', command=login).pack(fill='x', ipady=5)
        tk.Label(frame, text='Demo hesabı: owner@stokito.local / 1234',
                 bg='white', fg='#8994a3', font=('Arial', 9)).pack(pady=(16, 0))
        password.bind('<Return>', login)

    def logout(self):
        self.current_user = None
        self.show_login()

    def show_main(self):
        self.clear()
        header = tk.Frame(self.root, bg='#1f3b60', height=54)
        header.pack(fill='x')
        tk.Label(header, text='STOKITO 2.0', bg='#1f3b60', fg='white',
                 font=('Arial', 16, 'bold')).pack(side='left', padx=22, pady=12)
        tk.Label(header, text=f"{self.current_user.full_name} ({self.current_user.role})",
                 bg='#1f3b60', fg='white').pack(side='right', padx=20)
        body = ttk.Frame(self.root, padding=18)
        body.pack(fill='both', expand=True)
        top = ttk.Frame(body)
        top.pack(fill='x', pady=(0, 12))
        ttk.Label(top, text='Management Dashboard', font=('Arial', 20, 'bold')).pack(side='left')
        ttk.Button(top, text='Çıkış', command=self.logout).pack(side='right')
        self.notebook = ttk.Notebook(body)
        self.notebook.pack(fill='both', expand=True)

        role = self.current_user.role

        if role in {"OWNER", "CASHIER"}:
            self.dashboard_tab = ttk.Frame(
                self.notebook, padding=14
            )
            self.notebook.add(
                self.dashboard_tab, text='Dashboard'
            )
            self.build_dashboard()

        if role in {"OWNER", "CASHIER", "SUPPLIER"}:
            self.products_tab = ttk.Frame(
                self.notebook, padding=14
            )
            self.notebook.add(
                self.products_tab, text='Products & Stock'
            )
            self.build_products()

        if role in {"OWNER", "CASHIER"}:
            self.sales_tab = ttk.Frame(
                self.notebook, padding=14
            )
            self.notebook.add(
                self.sales_tab, text='Sales'
            )
            self.build_sales()

        if role == "OWNER":
            self.finance_tab = ttk.Frame(
                self.notebook, padding=14
            )
            self.forecast_tab = ttk.Frame(
                self.notebook, padding=14
            )
            self.reports_tab = ttk.Frame(
                self.notebook, padding=14
            )

            self.notebook.add(
                self.finance_tab, text='Financial Results'
            )
            self.notebook.add(
                self.forecast_tab, text='Demand Forecast'
            )
            self.notebook.add(
                self.reports_tab, text='CSV Reports'
            )

            self.build_finance()
            self.build_forecast()
            self.build_reports()


    def build_dashboard(self):
        for w in self.dashboard_tab.winfo_children(): w.destroy()
        summary = self.services['analytics'].get_dashboard_summary()
        cards = [('Total Products', summary['total_products']),
                 ('Low Stock', summary['low_stock_count']),
                 ('Active Orders', summary['active_orders_count']),
                 ('Sales Revenue', f"{summary['total_revenue']:.2f} TL")]
        row = ttk.Frame(self.dashboard_tab); row.pack(fill='x', pady=10)
        for title, value in cards:
            box = ttk.LabelFrame(row, text=title, padding=18); box.pack(side='left', fill='x', expand=True, padx=5)
            ttk.Label(box, text=str(value), font=('Arial', 19, 'bold')).pack()
        ttk.Label(self.dashboard_tab, text='Low Stock Alerts', font=('Arial', 14, 'bold')).pack(anchor='w', pady=(20, 8))
        tree = ttk.Treeview(self.dashboard_tab, columns=('product','stock','limit','suggestion'), show='headings', height=8)
        for col, title, width in [('product','Product',300),('stock','Current Stock',130),('limit','Critical Limit',130),('suggestion','Suggested Order',160)]:
            tree.heading(col, text=title); tree.column(col, width=width)
        tree.pack(fill='both', expand=True)
        for alert in summary['alerts']:
            tree.insert('', 'end', values=(alert['product_name'], alert['current_stock'], alert['low_stock_limit'], alert['suggested_reorder_qty']))
        if not summary['alerts']:
            tree.insert('', 'end', values=('No open low-stock alerts', '', '', ''))

    def build_products(self):
        for w in self.products_tab.winfo_children(): w.destroy()
        ttk.Label(self.products_tab, text='Product and Stock Management', font=('Arial', 15, 'bold')).pack(anchor='w', pady=(0, 10))
        cols = ('sku','name','category','stock','limit','target','price','status')
        self.product_tree = ttk.Treeview(self.products_tab, columns=cols, show='headings', height=15)
        heads = ['SKU','Product','Category','Stock','Low Limit','Target','Selling Price','Status']
        for c,h in zip(cols,heads): self.product_tree.heading(c,text=h); self.product_tree.column(c,width=115)
        self.product_tree.pack(fill='both', expand=True)
        bar = ttk.Frame(self.products_tab); bar.pack(fill='x', pady=10)
        ttk.Button(bar, text='Refresh', command=self.refresh_all).pack(side='left')
        if self.current_user.role == "OWNER":
            ttk.Button(bar, text='Export Inventory CSV', command=self.export_inventory).pack(side='right')
        self.refresh_products()

    def refresh_products(self):
        if not hasattr(self, 'product_tree'): return
        self.product_tree.delete(*self.product_tree.get_children())
        for p in self.repos['products'].list_all():
            self.product_tree.insert('', 'end', values=(p.sku,p.name,p.category,p.stock,p.low_stock_limit,p.target_stock,f'{p.selling_price:.2f} TL','LOW STOCK' if p.is_low_stock else 'NORMAL'))

    def build_sales(self):
        for w in self.sales_tab.winfo_children(): w.destroy()
        ttk.Label(self.sales_tab, text='New Sale', font=('Arial', 15, 'bold')).pack(anchor='w', pady=(0, 8))
        form=ttk.Frame(self.sales_tab); form.pack(fill='x', pady=(0, 12))
        products=self.repos['products'].list_all()
        self.sale_product_map={f'{p.sku} | {p.name} (Stock: {p.stock})':p.id for p in products}
        self.sale_product=ttk.Combobox(form, state='readonly', width=48, values=list(self.sale_product_map))
        if products: self.sale_product.current(0)
        self.sale_product.pack(side='left', padx=(0, 8))
        self.sale_quantity=ttk.Entry(form, width=10); self.sale_quantity.insert(0,'1'); self.sale_quantity.pack(side='left', padx=8)
        ttk.Button(form,text='Complete Sale',command=self.record_sale).pack(side='left',padx=8)
        ttk.Label(self.sales_tab, text='Sales History', font=('Arial', 13, 'bold')).pack(anchor='w', pady=(4, 8))
        cols=('receipt','date','items','total')
        self.sales_tree=ttk.Treeview(self.sales_tab,columns=cols,show='headings',height=16)
        for c,h,width in [('receipt','Receipt #',100),('date','Date',220),('items','Items',480),('total','Total',150)]: self.sales_tree.heading(c,text=h); self.sales_tree.column(c,width=width)
        self.sales_tree.pack(fill='both',expand=True)
        bar=ttk.Frame(self.sales_tab);bar.pack(fill='x',pady=10)
        ttk.Button(bar,text='Refresh',command=self.refresh_all).pack(side='left')
        if self.current_user.role == "OWNER":
            ttk.Button(bar, text='Export Sales CSV', command=self.export_sales).pack(side='right')
        self.refresh_sales()

    def refresh_sales(self):
        if not hasattr(self,'sales_tree'): return
        self.sales_tree.delete(*self.sales_tree.get_children())
        for sale in self.repos['sales'].list_all():
            items=', '.join(f'{x.product_name} x{x.quantity}' for x in sale.items)
            self.sales_tree.insert('','end',values=(sale.id,sale.created_at,items,f'{sale.total_amount:.2f} TL'))

    def record_sale(self):
        if (
            self.current_user is None
            or self.current_user.role not in {"OWNER", "CASHIER"}
        ):
            messagebox.showerror(
                'Access denied',
                'You are not authorized to record sales.'
            )
            return
        selected=self.sale_product.get()
        try:
            if selected not in self.sale_product_map:
                raise ValueError('Please select a product.')
            quantity=int(self.sale_quantity.get())
            self.services['inventory'].record_sale(self.current_user.id,[{'product_id':self.sale_product_map[selected],'quantity':quantity}])
            messagebox.showinfo('Sale completed','The sale was recorded and stock was updated.')
            self.refresh_all()
        except Exception as exc:
            messagebox.showerror('Sale error',str(exc))


    def build_finance(self):
        for w in self.finance_tab.winfo_children():
            w.destroy()

        ttk.Label(
            self.finance_tab,
            text='Financial Results',
            font=('Arial', 15, 'bold')
        ).pack(anchor='w', pady=(0, 12))

        summary = self.services['analytics'].get_dashboard_summary()

        def format_money(value):
            return 'N/A' if value is None else f'{value:.2f} TL'

        def format_percentage(value):
            return 'N/A' if value is None else f'{value:.2f}%'

        metrics = [
            ('Total Sales Revenue',
             format_money(summary['total_revenue'])),

            ('Cost of Goods Sold',
             format_money(summary['total_cost'])),

            ('Gross Profit',
             format_money(summary['gross_profit'])),

            ('Gross Profit Margin',
             format_percentage(summary['profit_margin'])),

            ('Current Inventory Cost',
             format_money(summary['inventory_cost_value']))
        ]

        grid = ttk.Frame(self.finance_tab)
        grid.pack(fill='x')

        for index, (title, value) in enumerate(metrics):
            card = ttk.LabelFrame(
                grid, text=title, padding=18
            )

            card.grid(
                row=index // 3,
                column=index % 3,
                sticky='nsew',
                padx=5,
                pady=5
            )

            ttk.Label(
                card,
                text=value,
                font=('Arial', 16, 'bold')
            ).pack()

        for column in range(3):
            grid.columnconfigure(column, weight=1)

        ttk.Label(
            self.finance_tab,
            text=(
                'Gross profit is calculated using the purchase '
                'cost recorded at the time of sale. Operating '
                'expenses and taxes are not included. N/A '
                'indicates unavailable historical cost data '
                'or an undefined profit margin.'
            ),
            wraplength=850
        ).pack(anchor='w', pady=18)



    def build_forecast(self):
        for w in self.forecast_tab.winfo_children(): w.destroy()
        ttk.Label(self.forecast_tab,text='Demand Forecast & Reorder Recommendations',font=('Arial',15,'bold')).pack(anchor='w',pady=(0,10))
        cols=('sku','product','stock','policy','average','suggested','cost')
        self.forecast_tree=ttk.Treeview(self.forecast_tab,columns=cols,show='headings',height=15)
        headings=['SKU','Product','Current Stock','Policy','Moving Average','Suggested Order','Estimated Cost']
        widths=[100,210,110,130,130,140,140]
        for c,h,w in zip(cols,headings,widths):self.forecast_tree.heading(c,text=h);self.forecast_tree.column(c,width=w)
        self.forecast_tree.pack(fill='both',expand=True)
        ttk.Label(self.forecast_tab,text='Recommendations are generated by the currently configured TARGET_GAP or MOVING_AVG strategy. Forecast quality depends on the available sales history.',wraplength=850).pack(anchor='w',pady=10)
        self.refresh_forecast()

    def refresh_forecast(self):
        if not hasattr(self,'forecast_tree'):return
        self.forecast_tree.delete(*self.forecast_tree.get_children())
        for p in self.repos['products'].list_all():
            rec=self.services['analytics'].get_reorder_recommendation(p.id)
            self.forecast_tree.insert('','end',values=(rec['sku'],rec['product_name'],rec['current_stock'],rec['policy'],(rec['moving_avg_demand'] if rec['forecast_available'] else 'Insufficient data'),rec['suggested_qty'],f"{rec['estimated_cost']:.2f} TL"))

    def build_reports(self):
        ttk.Label(self.reports_tab,text='Export business data for analysis',font=('Arial',15,'bold')).pack(anchor='w',pady=(0,15))
        ttk.Label(self.reports_tab,text='CSV files can be opened in Excel or imported into other analysis tools.',wraplength=700).pack(anchor='w',pady=(0,20))
        ttk.Button(self.reports_tab,text='Export Inventory Report',command=self.export_inventory).pack(anchor='w',pady=7,ipadx=12,ipady=5)
        ttk.Button(self.reports_tab,text='Export Sales Report',command=self.export_sales).pack(anchor='w',pady=7,ipadx=12,ipady=5)

    def export_inventory(self):
        if (
            self.current_user is None
            or self.current_user.role != "OWNER"
        ):
            messagebox.showerror(
                'Access denied',
                'Only the owner can export reports.'
            )
            return
        path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV files','*.csv')],initialfile='stokito_inventory_report.csv')
        if not path:return
        try:
            export_inventory_csv(self.repos['products'].list_all(),path)
            messagebox.showinfo('Export successful',f'Inventory report saved:\n{path}')
        except Exception as exc: messagebox.showerror('Export error',str(exc))

    def export_sales(self):
        if (
            self.current_user is None
            or self.current_user.role != "OWNER"
        ):
            messagebox.showerror(
                'Access denied',
                'Only the owner can export reports.'
            )
            return
        path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV files','*.csv')],initialfile='stokito_sales_report.csv')
        if not path:return
        try:
            export_sales_csv(self.repos['sales'].list_all(),path)
            messagebox.showinfo('Export successful',f'Sales report saved:\n{path}')
        except Exception as exc: messagebox.showerror('Export error',str(exc))

    def refresh_all(self):
        if self.current_user is None:
            return

        role = self.current_user.role

        if role in {"OWNER", "CASHIER"}:
            self.build_dashboard()
            self.build_sales()

        if role in {"OWNER", "CASHIER", "SUPPLIER"}:
            self.refresh_products()

        if role == "OWNER":
            self.build_finance()
            self.build_forecast()

if __name__ == '__main__':
    root = tk.Tk()
    StokitoDesktop(root)
    if root.winfo_exists():
        root.mainloop()
