function metrics = calculus_metrics(solution_time, solution_state, params)
% Calculus Metrics: derivatives, integrals, and energy balance.

time = solution_time(:);
state = solution_state';
if size(state, 1) < 2
    error('calculus_metrics requires at least two trajectory samples.');
end

x = state(:, 1);
h = state(:, 2);
V = state(:, 3);
gamma = state(:, 4);

rho = arrayfun(@(altitude) density_ode(altitude, params), h);
AR = params.wingspan^2 / params.wing_area;
alpha_rad = params.alpha * params.degree_to_radian;
CL = params.CL0 + params.lift_curve_slope * alpha_rad;
CD = params.CD0 + CL^2 / (params.pi * params.oswald_efficiency * AR);
D = 0.5 * rho .* V.^2 * params.wing_area * CD;
L = 0.5 * rho .* V.^2 * params.wing_area * CL;

% Differential calculus: velocities and accelerations from the point-mass ODE.
dxdt = V .* cos(gamma) + params.Wx;
dhdt = V .* sin(gamma) + params.Wh;
dVdt = (-D - params.mass * params.gravity * sin(gamma)) / params.mass;
jerk = gradient(dVdt, time);

glide_ratio = dxdt ./ dhdt;
glide_ratio(dhdt == 0) = 0;

% Integral calculus: horizontal range over time.
range_integral = trapz(time, V .* cos(gamma) + params.Wx);

% Integral calculus: work done by drag force through the air.
drag_work = trapz(time, D .* V);

% Differential and integral calculus: mechanical energy and its time derivative.
energy = params.mass * params.gravity * h + 0.5 * params.mass * V.^2;
% Differential calculus: dE/dt = mg dh/dt + mV dV/dt.
dE_dt = params.mass * params.gravity * dhdt + params.mass * V .* dVdt;
wind_work = params.mass * params.gravity * params.Wh;
energy_balance_residual = dE_dt - (-D .* V + wind_work);

metrics = struct();
metrics.velocity = dxdt;
metrics.acceleration = dVdt;
metrics.jerk = jerk;
metrics.sink_rate = dhdt;
metrics.glide_ratio = glide_ratio;
metrics.range = range_integral;
metrics.drag_work = drag_work;
metrics.energy = energy;
metrics.dE_dt = dE_dt;
metrics.wind_work = wind_work;
metrics.energy_balance_residual = energy_balance_residual;
metrics.energy_balance_max_error = max(abs(energy_balance_residual));
metrics.L = L;
metrics.D = D;
end
