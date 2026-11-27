function dydt = glider_ode(t, state, params)
% ODE system: derivatives of horizontal position, altitude, airspeed, and gamma.
x = state(1);
h = state(2);
V = state(3);
gamma = state(4);

% Differential equation solution: solve d(rho)/dh = -rho/H exactly.
rho = params.rho0 * exp(-h / params.scale_height);
AR = params.wingspan^2 / params.wing_area;
alpha_rad = params.alpha * params.degree_to_radian;
CL = params.CL0 + params.lift_curve_slope * alpha_rad;
CD = params.CD0 + CL^2 / (params.pi * params.oswald_efficiency * AR);
L = 0.5 * rho * V^2 * params.wing_area * CL;
D = 0.5 * rho * V^2 * params.wing_area * CD;

horizontal_wind = params.Wx + params.custom_wind + ...
    params.gust_amplitude * sin(params.gust_frequency * t);
dydt = [V * cos(gamma) + horizontal_wind;
         V * sin(gamma) + params.Wh;
         (-D - params.mass * params.gravity * sin(gamma)) / params.mass;
         (L - params.mass * params.gravity * cos(gamma)) / (params.mass * V)];
end
