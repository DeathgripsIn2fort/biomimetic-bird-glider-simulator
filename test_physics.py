"""Run the Stage 3 MATLAB-only physics tests."""

from app.matlab_bridge import MatlabBridge, MatlabBridgeError


def main() -> None:
    try:
        result = MatlabBridge.call("physics_test")
        print(f"Flight time: {float(result['flight_time']):.6f} s")
        print(f"Range: {float(result['range']):.6f} m")
        print(f"Final altitude: {float(result['final_altitude']):.6f} m")
        print(
            "Energy balance max error: "
            f"{float(result['energy_balance_max_error']):.12f} "
            f"W (tolerance {float(result['energy_tolerance']):.12f} W)"
        )
        print(f"Analytic alpha*: {float(result['alpha_star']):.6f} deg")
        print(
            f"Numerical alpha*: {float(result['numerical_alpha_star']):.6f} deg"
        )
        print(f"Alpha difference: {float(result['alpha_error']):.6f} deg")
        print(f"Analytic max L/D: {float(result['LD_star']):.6f}")
        print(f"Numerical max L/D: {float(result['numerical_LD']):.6f}")
        print(f"Energy check passed: {bool(result['energy_pass'])}")
        print(f"Alpha check passed: {bool(result['alpha_pass'])}")
        print(f"All checks passed: {bool(result['all_pass'])}")
        if not bool(result["all_pass"]):
            raise SystemExit(1)
    except MatlabBridgeError as exc:
        print(f"MATLAB physics error: {exc}")
        raise SystemExit(1)
    finally:
        MatlabBridge.shutdown()


if __name__ == "__main__":
    main()
