function result = act(alpha_current, command, dt, params)
% ACT: Cognitive motor stage; rate-limits and stalls the commanded wing angle.
uncapped_alpha = alpha_current + command;
stall_alpha = params.stall_angle;
alpha_candidate = min(max(uncapped_alpha, -stall_alpha), stall_alpha);

maximum_change = params.wing_angle_rate_limit * dt;
alpha_change = min(max(alpha_candidate - alpha_current, -maximum_change), maximum_change);
alpha_next = alpha_current + alpha_change;

result = struct();
result.alpha = alpha_next;
result.requested_alpha = uncapped_alpha;
result.stall_limited = abs(uncapped_alpha) >= stall_alpha;
result.rate_limited = abs(alpha_candidate - alpha_current) > maximum_change;
end
