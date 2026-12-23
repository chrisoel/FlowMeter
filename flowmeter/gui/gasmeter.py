from flowmeter.gui.meterinput import MeterInputGUI
from flowmeter.logic.meters import GasMeter


class GasMeterGUI(MeterInputGUI):
    meter_class = GasMeter
    name = "Gas"
    integer_digits = 5
    decimals = 3
    width = 590
