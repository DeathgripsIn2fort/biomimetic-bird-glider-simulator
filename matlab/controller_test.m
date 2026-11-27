function result = controller_test()
% CONTROLLER_TEST: Prove PID control moves alpha toward the optimal value.
params = read_registry();
optimum = optimal_glide(params);
alpha_star = optimum.alpha_star;

time = 0;
controlled_state = [params.starting_x; params.h0; params.V0; ...
    params.gamma0 * params.degree_to_radian];
ghost_state = controlled_state;
controlled_alpha = params.alpha;
ghost_alpha = params.alpha;

pid_state = struct('integral', 0, 'previous_error', 0);
prior_sense = [params.V0; params.h0; params.gamma0 * params.degree_to_radian; 0; 0];
alpha_history = controlled_alpha;
time_history = time;
last_process = struct();
last_act = struct();

while time < params.controller_test_duration
    dt = params.time_window;

    dxdt = controlled_state(3) * cos(controlled_state(4)) + params.Wx;
    dhdt = controlled_state(3) * sin(controlled_state(4)) + params.Wh;
    dVdt = 0;

    measurement = struct('V', controlled_state(3), 'h', controlled_state(2), ...
        'gamma', controlled_state(4), 'dVdt', dVdt, 'dhdt', dhdt);
    sensed = sense(measurement, time, params, prior_sense);

    process_result = process(sensed, alpha_star, controlled_alpha, pid_state, dt, params);
    act_result = act(controlled_alpha, process_result.command, dt, params);
    alpha_before_act = controlled_alpha;
    controlled_alpha = act_result.alpha;
    last_process = process_result;
    last_act = act_result;

    controlled_params = params;
    controlled_params.alpha = controlled_alpha;
    controlled_window = step_simulation(time, controlled_state, controlled_params);
    controlled_state = controlled_window.state_final;

    ghost_params = params;
    ghost_params.alpha = ghost_alpha;
    ghost_window = step_simulation(time, ghost_state, ghost_params);
    ghost_state = ghost_window.state_final;

    pid_state.integral = process_result.integral;
    pid_state.previous_error = process_result.error;
    prior_sense = [sensed.V; sensed.h; sensed.gamma; sensed.dVdt; sensed.dhdt];

    time = controlled_window.time_final;
    time_history = [time_history, time];
    alpha_history = [alpha_history, controlled_alpha];
end

alpha_error = abs(controlled_alpha - alpha_star);
result = struct();
result.initial_alpha = params.alpha;
result.alpha_star = alpha_star;
result.final_alpha = controlled_alpha;
result.alpha_error = alpha_error;
result.controller_pass = alpha_error <= params.test_alpha_tolerance;
result.time_history = time_history;
result.alpha_history = alpha_history;
result.controlled_trajectory = controlled_state;
result.ghost_trajectory = ghost_state;
result.pid = pid_state;
result.alpha_target_process = alpha_star;
result.alpha_target_test = alpha_star;
result.P_term = params.Kp * last_process.error;
result.I_term = params.Ki * last_process.integral;
result.D_term = params.Kd * last_process.derivative;
result.command_before_limit = last_process.command;
result.command_after_limit = last_act.alpha - alpha_before_act;
result.requested_alpha = last_act.requested_alpha;
result.final_alpha_before_act = alpha_before_act;
result.anti_windup_active = abs(last_process.integral) >= params.anti_windup_limit;
result.stall_limited = last_act.stall_limited;
result.rate_limited = last_act.rate_limited;
end
