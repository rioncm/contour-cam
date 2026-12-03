"""Confirm physical artwork dimensions before importing SVG geometry."""
from PyQt5.QtWidgets import (QDialog, QDialogButtonBox, QDoubleSpinBox,
                            QFormLayout, QLabel, QComboBox)


class SVGSizeDialog(QDialog):
    def __init__(self, drawing, parent=None):
        super().__init__(parent)
        self.setWindowTitle('SVG artwork dimensions')
        layout = QFormLayout(self)
        page_w, page_h = drawing.page_size_mm
        art_w, art_h = drawing.artwork_size_mm
        summary = QLabel(
            'Confirm the finished artwork size before importing.\n'
            f'SVG width / height: {drawing.source_dimensions[0]} / {drawing.source_dimensions[1]}\n'
            f'Interpreted page: {page_w:.3f} × {page_h:.3f} mm\n'
            f'Artwork bounds: {art_w / 25.4:.3f} × {art_h / 25.4:.3f} in '
            f'({art_w:.3f} × {art_h:.3f} mm)\n'
            'Unitless SVG values are interpreted at 96 pixels per inch.')
        layout.addRow(summary)
        self.units = QComboBox()
        self.units.addItems(['inches', 'millimeters'])
        layout.addRow('Input units:', self.units)
        self.width = QDoubleSpinBox()
        self.length = QDoubleSpinBox()
        for field, value in ((self.width, art_w), (self.length, art_h)):
            field.setDecimals(6)
            field.setRange(0 if value == 0 else 0.000001, 10000000)
            field.setValue(value / 25.4)
            field.setEnabled(value != 0)
        layout.addRow('Artwork width (X):', self.width)
        layout.addRow('Artwork length (Y):', self.length)
        layout.addRow(QLabel('Dimensions apply to artwork, excluding page margins.\n'
                            'Width and length scale independently; changing their ratio stretches the pattern.'))
        self.units.currentIndexChanged.connect(self.change_units)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def change_units(self, index):
        factor = 25.4 if index == 1 else 1 / 25.4
        self.width.setValue(self.width.value() * factor)
        self.length.setValue(self.length.value() * factor)

    def size_mm(self):
        factor = 25.4 if self.units.currentIndex() == 0 else 1
        return self.width.value() * factor, self.length.value() * factor
