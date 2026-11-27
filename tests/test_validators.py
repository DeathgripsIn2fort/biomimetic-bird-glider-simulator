import unittest
from copy import deepcopy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.validators import (
    RegistryValidationError,
    build_dependency_graph,
    detect_cycle,
    load_registry,
    topological_order,
    validate_expression,
    validate_value,
)


class RegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load_registry()

    def test_registry_contains_all_core_and_extra_variables(self):
        ids = {variable["id"] for variable in self.registry}
        core_ids = {
            "mass", "wing_area", "wingspan", "rho0", "h0", "V0", "gamma0",
            "alpha", "lift_curve_slope", "CD0", "oswald_efficiency", "Wx",
            "Wh", "gravity", "Kp",
        }
        extra_ids = {
            "CL0", "stall_angle", "scale_height", "Ki", "Kd",
            "anti_windup_limit", "wing_angle_rate_limit", "sensor_delay",
            "sensor_noise", "thermal_radius", "thermal_centre_x",
            "gust_amplitude", "gust_frequency", "ground_height", "starting_x",
            "simulation_speed", "time_window", "ode_rel_tol", "ode_abs_tol",
            "max_flight_time",
        }
        self.assertTrue(core_ids | extra_ids <= ids)
        self.assertIn("aspect_ratio", ids)

    def test_expression_accepts_whitelist(self):
        validate_expression("wingspan^2/wing_area + 5*sin(t)", self.registry)

    def test_expression_rejects_eval_and_unknown_names(self):
        with self.assertRaises(RegistryValidationError):
            validate_expression("eval('2+2')", self.registry)
        with self.assertRaises(RegistryValidationError):
            validate_expression("unknown_variable + 1", self.registry)

    def test_expression_rejects_dangerous_attribute_access(self):
        with self.assertRaises(RegistryValidationError):
            validate_expression("__import__('os').system('dir')", self.registry)

    def test_hard_errors_for_physical_domain(self):
        variables = {variable["id"]: variable for variable in self.registry}
        for variable_id in ("wing_area", "mass", "wingspan"):
            errors = validate_value(variables[variable_id], 0)
            self.assertTrue(any("greater than zero" in error for error in errors))

    def test_nan_is_error(self):
        variable = next(item for item in self.registry if item["id"] == "mass")
        errors = validate_value(variable, float("nan"))
        self.assertTrue(errors)

    def test_soft_range_is_warning_only(self):
        variable = next(item for item in self.registry if item["id"] == "mass")
        errors = validate_value(variable, variable["soft_max"] + 1)
        self.assertTrue(any("soft range" in error for error in errors))
        self.assertNotEqual(errors, ["Mass must be greater than zero."])

    def test_dependency_graph_and_topological_order(self):
        graph, _ = build_dependency_graph(self.registry)
        order = topological_order(self.registry)
        positions = {variable_id: index for index, variable_id in enumerate(order)}
        for variable_id, dependencies in graph.items():
            for dependency in dependencies:
                self.assertLess(positions[dependency], positions[variable_id])

    def test_cycle_detection(self):
        registry = deepcopy(self.registry[:3])
        registry[0]["mode"] = "FUNCTION_OF_STATE/OTHER_VARIABLES"
        registry[0]["expression"] = "wing_area"
        registry[1]["mode"] = "FUNCTION_OF_STATE/OTHER_VARIABLES"
        registry[1]["expression"] = "wingspan"
        registry[2]["mode"] = "FUNCTION_OF_STATE/OTHER_VARIABLES"
        registry[2]["expression"] = "mass"
        with self.assertRaises(RegistryValidationError):
            detect_cycle(registry)


if __name__ == "__main__":
    unittest.main()
