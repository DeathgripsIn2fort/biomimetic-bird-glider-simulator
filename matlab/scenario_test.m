function result = scenario_test()
% SCENARIO_TEST: Run default, changed-registry, time-wind, and user-wind cases.
params = read_registry();
result = struct();

result.default = run_scenario(params, struct());

wingspan_changed = struct();
wingspan_changed.wingspan = params.wingspan * params.scenario_wingspan_multiplier;
wingspan_changed.switch_time = params.scenario_switch_time;
result.changed_wingspan = run_scenario(params, wingspan_changed);

time_wind = struct();
time_wind.time_wind = true;
result.time_function_wind = run_scenario(params, time_wind);

custom_wind = struct();
custom_wind.custom_wind = params.gust_amplitude;
result.user_added_variable = run_scenario(params, custom_wind);

result.all_pass = result.default.completed && result.changed_wingspan.completed && ...
    result.time_function_wind.completed && result.user_added_variable.completed;
end

function scenario = run_scenario(params, scenario_overrides)
time = 0;
state = [params.starting_x; params.h0; params.V0; params.gamma0 * params.degree_to_radian];
wingspan = params.wingspan;

while state(2) > params.ground_height && time < params.max_flight_time
    overrides = struct();
    if isfield(scenario_overrides, 'wingspan') && time >= scenario_overrides.switch_time
        overrides.wingspan = scenario_overrides.wingspan;
    end
    if isfield(scenario_overrides, 'custom_wind')
        overrides.custom_wind = scenario_overrides.custom_wind;
    end
    if isfield(scenario_overrides, 'time_wind')
        overrides.Wx = params.Wx + params.gust_amplitude * sin(params.gust_frequency * time);
    end

    window = step_simulation(time, state, overrides);
    time = window.time_final;
    state = window.state_final;
    wingspan = window.params.wingspan;
end

scenario = struct();
scenario.completed = (time > 0);
scenario.flight_time = time;
scenario.final_x = state(1);
scenario.final_h = state(2);
scenario.final_V = state(3);
scenario.final_gamma = state(4);
scenario.final_wingspan = wingspan;
end
