function result = step_simulation(time, state, overrides)
% Integral window: advance one ode45 time window and return the new state.
if nargin < 3
    overrides = struct();
end
params = read_registry(overrides);
[solution_time, solution_state] = ode45(@(t, y) glider_ode(t, y, params), ...
    [time, time + params.time_window], state(:), ...
    odeset('RelTol', params.ode_rel_tol, 'AbsTol', params.ode_abs_tol));

result = struct();
result.time = solution_time';
result.state = solution_state';
result.state_final = solution_state(end, :)';
result.time_final = solution_time(end);
result.params = params;
end
