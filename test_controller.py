"""Run the Stage 4 MATLAB cognitive-controller test."""

from app.matlab_bridge import MatlabBridge, MatlabBridgeError


def main() -> None:
    try:
        result = MatlabBridge.call("controller_test")
        initial = float(result["initial_alpha"])
        target = float(result["alpha_star"])
        final = float(result["final_alpha"])
        error = float(result["alpha_error"])
        passed = bool(result["controller_pass"])

        print(f"Initial alpha: {initial:.6f} deg")
        print(f"Target alpha*: {target:.6f} deg")
        print(f"Final alpha: {final:.6f} deg")
        print(f"Absolute alpha error: {error:.6f} deg")
        print(f"Controller passes: {passed}")
        print(
            f"Alpha target in process/test: "
            f"{float(result['alpha_target_process']):.6f} / "
            f"{float(result['alpha_target_test']):.6f} deg"
        )
        print(f"P term: {float(result['P_term']):.6f}")
        print(f"I term: {float(result['I_term']):.6f}")
        print(f"D term: {float(result['D_term']):.6f}")
        print(f"Command before limits: {float(result['command_before_limit']):.6f}")
        print(f"Requested alpha: {float(result['requested_alpha']):.6f} deg")
        print(f"Command after act: {float(result['command_after_limit']):.6f}")
        print(f"Anti-windup active: {bool(result['anti_windup_active'])}")
        print(f"Stall limited: {bool(result['stall_limited'])}")
        print(f"Rate limited: {bool(result['rate_limited'])}")

        if not passed:
            raise SystemExit(1)
    except MatlabBridgeError as exc:
        print(f"MATLAB controller error: {exc}")
        raise SystemExit(1)
    finally:
        MatlabBridge.shutdown()


if __name__ == "__main__":
    main()
