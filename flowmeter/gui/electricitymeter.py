from flowmeter.gui.meterinput import MeterInputGUI
from flowmeter.logic.meters import ElectricityMeter


class ElectricityMeterGUI(MeterInputGUI):
    meter_class = ElectricityMeter
    name = "Strom"
    integer_digits = 6
    decimals = 1
    width = 490
