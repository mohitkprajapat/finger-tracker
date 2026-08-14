import os
import warnings

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
os.environ.setdefault("GLOG_minloglevel", "3")

warnings.filterwarnings(
    "ignore", category=UserWarning, module="google.protobuf.symbol_database"
)

from hand_pointer import hand_tracking_thread, run_overlay
import threading
SHOW_WEBCAM_FEED = True

if __name__ == "__main__":
    t = threading.Thread(target=hand_tracking_thread, kwargs={"show_feed": SHOW_WEBCAM_FEED}, daemon=True)
    t.start()
    run_overlay()
