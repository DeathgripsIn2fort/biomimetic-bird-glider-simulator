function result = physics_test()
% PHYSICS_TEST: Run the registry-only default flight and calculus checks.
params = read_registry();

time = 0;
state = [params.starting_x; params.h0; params.V0; ...
    params.gamma0 * params.degree_to_radian];
trajectory_time = time;
trajectory_state = state';

while trajectory_state(end, 2) > params.ground_height && time < params.max_flight_time
    window_result = step_simulation(time, state, struct());
    time = window_result.time_final;
    state = window_result.state_final;
    trajectory_time = [trajectory_time, window_result.time];
    trajectory_state = [trajectory_state; window_result.state'];
end

metrics = calculus_metrics(trajectory_time, trajectory_state', params);
optimum = optimal_glide(params);

energy_pass = metrics.energy_balance_max_error <= params.test_energy_tolerance;
alpha_pass = optimum.alpha_error <= params.test_alpha_tolerance;

result = struct();
result.flight_time = time;
result.range = trajectory_state(end, 1) - trajectory_state(1, 1);
result.final_altitude = trajectory_state(end, 2);
result.energy_balance_max_error = metrics.energy_balance_max_error;
result.energy_tolerance = params.test_energy_tolerance;
result.energy_pass = energy_pass;
result.alpha_star = optimum.alpha_star;
result.numerical_alpha_star = optimum.numerical_alpha_star;
result.alpha_error = optimum.alpha_error;
result.alpha_tolerance = params.test_alpha_tolerance;
result.alpha_pass = alpha_pass;
result.LD_star = optimum.LD_star;
result.numerical_LD = optimum.numerical_LD;
result.all_pass = energy_pass && alpha_pass;
end
