function dydt = glider_ode(t, state, params)
% ODE Model: derivatives of position, altitude, airspeed, and flight path angle.

x = state(1);
h = state(2);
V = state(3);
gamma = state(4);

rho = density_ode(h, params);
AR = params.wingspan^2 / params.wing_area;
alpha_rad = params.alpha * params.degree_to_radian;
CL = params.CL0 + params.lift_curve_slope * alpha_rad;
CD = params.CD0 + CL^2 / (params.pi * params.oswald_efficiency * AR);

% Integral calculus setup: aerodynamics are forces under the velocity integrals.
L = 0.5 * rho * V^2 * params.wing_area * CL;
D = 0.5 * rho * V^2 * params.wing_area * CD;

% Differential calculus: ground velocity components.
dxdt = V * cos(gamma) + params.Wx;
dhdt = V * sin(gamma) + params.Wh;

% Differential calculus: point-mass ODE derivatives.
dVdt = (-D - params.mass * params.gravity * sin(gamma)) / params.mass;
dgammadt = (L - params.mass * params.gravity * cos(gamma)) / (params.mass * V);

% dx/dt, dh/dt, dV/dt, and dgamma/dt.
dydt = [dxdt; dhdt; dVdt; dgammadt];
end
