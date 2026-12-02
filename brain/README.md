# brain/

Runs on the Jetson Orin Nano Super (or any laptop) and drives Qroot through the [Qroot link](../docs/qroot-link.md).

```bash
pip install -e ../qroot_link
# <robot-ip>: run `hostname -I` on the robot
mkdir -p ~/.config/qroot && scp <user>@<robot-ip>:.config/qroot/link.key ~/.config/qroot/
python teleop.py <robot-ip>                      # keyboard, works over SSH
python follow.py <robot-ip> --camera 0 --dry-run # print commands only
python follow.py <robot-ip> --camera 0 --show    # drive
```

| File | What |
|---|---|
| `teleop.py` | Keyboard teleop, including e-stop (`x`) and pause (`p`) |
| `follow_control.py` | Follow-a-person control law (bbox → vx, wz); pure Python, unit-tested |
| `follow.py` | Camera → detector → control law → link |
| `detectors.py` | `hog` baseline (OpenCV only, slow). Add a TensorRT detector here for the event. |

On the Jetson, use JetPack's system OpenCV (it has GStreamer support for CSI cameras) rather than
`pip install opencv-python`.
