# Copy to third_party/marcos_client/local_config.py (gitignored there) and edit.
ip_address = "localhost"        # "localhost" = simulator in Docker; else the Red Pitaya's IP
port = 11111
fpga_clk_freq_MHz = 122.88      # SDRLab 122-16
grad_board = "gpa-fhdo"         # required by marcos_client even without gradient coils
gpa_fhdo_current_per_volt = 2.5
