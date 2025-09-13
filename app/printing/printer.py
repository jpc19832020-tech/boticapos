# app/printing/printer.py

from PySide6.QtPrintSupport import QPrinter, QPrintDialog
from PySide6.QtGui import QPainter, QTextDocument
from PySidere6.QtCore import QSizeF

from app.core.config import settings

class ThermalPrinter:
    def __init__(self, printer_name=None):
        self.printer_name = printer_name or settings.TICKET_PRINTER_NAME

    def print_receipt(self, sale_data):
        printer = QPrinter()
        printer.setPrinterName(self.printer_name)
        printer.setPageSize(QPrinter.Custom)
        printer.setPaperSize(QSizeF(80, 297), QPrinter.Millimeter)  # 80mm width, standard height

        dialog = QPrintDialog(printer)
        if dialog.exec() == QPrintDialog.Accepted:
            painter = QPainter()
            painter.begin(printer)

            # Create a QTextDocument to layout the receipt
            doc = QTextDocument()
            # Set the document content here based on sale_data
            html = self._generate_receipt_html(sale_data)
            doc.setHtml(html)
            doc.drawContents(painter)

            painter.end()

    def _generate_receipt_html(self, sale_data):
        # This is a template for the receipt. You can customize it with your own HTML and CSS.
        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: monospace; font-size: 10pt; }}
                .header {{ text-align: center; }}
                .items-table {{ width: 100%; border-collapse: collapse; }}
                .items-table th, .items-table td {{ border-bottom: 1px solid #ccc; padding: 4px; }}
                .totals {{ text-align: right; margin-top: 10px; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h2>{settings.APP_NAME}</h2>
                <p>RUC: {settings.RUC}</p>
                <p>{settings.ADDRESS}</p>
                <p>Tel: {settings.PHONE}</p>
            </div>
            <hr>
            <p>Venta #{sale_data['id']}</p>
            <p>Fecha: {sale_data['date']}</p>
            <p>Cliente: {sale_data['customer']}</p>
            <hr>
            <table class="items-table">
                <thead>
                    <tr>
                        <th>Prod</th>
                        <th>Cant</th>
                        <th>P.U.</th>
                        <th>Subt.</th>
                    </tr>
                </thead>
                <tbody>
        """
        for item in sale_data['items']:
            html += f"""
                    <tr>
                        <td>{item['name']}</td>
                        <td>{item['quantity']}</td>
                        <td>{item['price']:.2f}</td>
                        <td>{item['subtotal']:.2f}</td>
                    </tr>
            """
        html += f"""
                </tbody>
            </table>
            <div class="totals">
                <p><strong>Subtotal:</strong> {sale_data['subtotal']:.2f}</p>
                <p><strong>Descuento:</strong> {sale_data['discount']:.2f}</p>
                <p><strong>Total:</strong> {sale_data['total']:.2f}</p>
            </div>
            <hr>
            <div class="footer" style="text-align: center;">
                <p>¡Gracias por su compra!</p>
            </div>
        </body>
        </html>
        """
        return html

