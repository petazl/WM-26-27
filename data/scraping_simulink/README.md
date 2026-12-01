recovered_signals.csv: every CAN signal the old VCU sends or receives, one row per signal. It gives the ID, message name, start bit, length, byte order, scale, offset and units. It's the rebuilt DBC as a spreadsheet.

raptor_inventory.csv: every Raptor block in the old Simulink models (237), one row per block. It gives the model, block type, name, all its saved settings and its signal names. This covers CAN messages, I/O pins, calibration values, faults and so on.
