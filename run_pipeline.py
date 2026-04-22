from pipeline import run_pipeline
from send_to_api import send_signals

def main():
    wb_file = "raw_data/test_no_comm.csv"
    fao_file = "raw_data/test_no_comm.csv" # dataset can be changed here

    # wb_file = "raw_data/world_bank.csv"
    # fao_file = "raw_data/fao.csv" 

    data = run_pipeline(wb_file, fao_file)

    send_signals(data)

if __name__ == "__main__":
    main()