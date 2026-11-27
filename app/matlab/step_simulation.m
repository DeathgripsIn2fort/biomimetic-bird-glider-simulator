function result = step_simulation(time, state, overrides)
% Step Simulation: Advance the point-mass ODE through one small time window.
if nargin < 3
    overrides = struct();
end
params = read_registry(overrides);

window = params.time_window;
time_span = [time, time + window];
options = odeset('RelTol', params.ode_rel_tol, 'AbsTol', params.ode_abs_tol);
[solution_time, solution_state] = ode45(@(t, y) glider_ode(t, y, params), ...
    time_span, state(:), options);

result = struct();
result.time = solution_time';
result.state = solution_state';
result.state_final = solution_state(end, :)';
result.time_final = solution_time(end);
result.params = params;
end
