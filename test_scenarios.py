"""Final MATLAB scenario smoke test for Stage 8."""

from app.matlab_bridge import MatlabBridge, MatlabBridgeError


def main() -> None:
    try:
        result = MatlabBridge.call("scenario_test")
        names = (
            ("default", "Default flight"),
            ("changed_wingspan", "Mid-flight wingspan change"),
            ("time_function_wind", "Time-function wind"),
            ("user_added_variable", "User-added variable"),
        )
        all_pass = True
        for key, label in names:
            case = result[key]
            completed = bool(case["completed"])
            all_pass = all_pass and completed
            print(
                f"{label}: completed={completed}, "
                f"time={float(case['flight_time']):.6f} s, "
                f"x={float(case['final_x']):.6f} m, "
                f"h={float(case['final_h']):.6f} m, "
                f"V={float(case['final_V']):.6f} m/s"
            )
            if key == "changed_wingspan":
                print(
                    f"  Final wingspan={float(case['final_wingspan']):.6f} m"
                )
        print(f"All scenario checks passed: {bool(result['all_pass']) and all_pass}")
        if not (bool(result["all_pass"]) and all_pass):
            raise SystemExit(1)
    except MatlabBridgeError as exc:
        print(f"MATLAB scenario error: {exc}")
        raise SystemExit(1)
    finally:
        MatlabBridge.shutdown()


if __name__ == "__main__":
    main()
