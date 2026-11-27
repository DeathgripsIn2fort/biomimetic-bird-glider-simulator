function result = process(sensed, alpha_star, alpha_current, pid_state, dt, params)
% PROCESS: Cognitive subconscious stage; PID control uses derivatives and integrals.
if nargin < 5
    dt = params.time_window;
end

e = alpha_star - alpha_current;
integral = pid_state.integral + e * dt;
integral = min(max(integral, -params.anti_windup_limit), params.anti_windup_limit);

if dt > 0
    derivative = (e - pid_state.previous_error) / dt;
else
    derivative = 0;
end

u = params.Kp * e + params.Ki * integral + params.Kd * derivative;

result = struct();
result.error = e;
result.integral = integral;
result.derivative = derivative;
result.command = u;
end
