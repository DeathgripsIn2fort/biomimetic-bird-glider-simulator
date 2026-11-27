function result = optimal_glide(params)
% Optimisation: set d(CL/CD)/dCL = 0 to find the optimal lift coefficient.
if nargin < 1
    params = read_registry();
end

AR = params.wingspan^2 / params.wing_area;
induced_drag_factor = 1 / (params.pi * params.oswald_efficiency * AR);

% Derivative calculus: d(CL/CD)/dCL = 0 gives CL*.
CL_star = sqrt(params.CD0 / induced_drag_factor);
alpha_star_rad = (CL_star - params.CL0) / params.lift_curve_slope;
alpha_star = alpha_star_rad / params.degree_to_radian;

CD_star = params.CD0 + induced_drag_factor * CL_star^2;
LD_star = CL_star / CD_star;

alpha_min = -params.stall_angle;
alpha_max = params.stall_angle;
objective = @(alpha_deg) -polynomial_ld(alpha_deg, params, AR);
options = optimset('Display', 'off');
numerical_alpha_star = fminbnd(objective, alpha_min, alpha_max, options);
numerical_LD = -objective(numerical_alpha_star);

% Finite differences: Hessian of glide ratio in (alpha, V).
alpha_step = 0.1;
V_step = 0.1;
alpha0 = numerical_alpha_star;
V0 = params.V0;
f0 = glide_ratio_surface(alpha0, V0, params, AR);
f_alpha_plus = glide_ratio_surface(alpha0 + alpha_step, V0, params, AR);
f_alpha_minus = glide_ratio_surface(alpha0 - alpha_step, V0, params, AR);
f_V_plus = glide_ratio_surface(alpha0, V0 + V_step, params, AR);
f_V_minus = glide_ratio_surface(alpha0, V0 - V_step, params, AR);
f_both_plus = glide_ratio_surface(alpha0 + alpha_step, V0 + V_step, params, AR);
f_both_minus = glide_ratio_surface(alpha0 - alpha_step, V0 - V_step, params, AR);
f_cross_plus = glide_ratio_surface(alpha0 + alpha_step, V0 - V_step, params, AR);
f_cross_minus = glide_ratio_surface(alpha0 - alpha_step, V0 + V_step, params, AR);

f_alpha_alpha = (f_alpha_plus - 2 * f0 + f_alpha_minus) / alpha_step^2;
f_V_V = (f_V_plus - 2 * f0 + f_V_minus) / V_step^2;
f_alpha_V = (f_both_plus - f_both_minus - f_cross_plus + f_cross_minus) / (4 * alpha_step * V_step);
Hessian = [f_alpha_alpha, f_alpha_V; f_alpha_V, f_V_V];

result = struct();
result.CL_star = CL_star;
result.alpha_star = alpha_star;
result.LD_star = LD_star;
result.numerical_alpha_star = numerical_alpha_star;
result.numerical_LD = numerical_LD;
result.alpha_error = abs(alpha_star - numerical_alpha_star);
result.Hessian = Hessian;
result.hessian_determinant = det(Hessian);
result.maximum_confirmed = (f_alpha_alpha < 0) && (det(Hessian) > 0);
end

function LD = polynomial_ld(alpha_deg, params, AR)
alpha_rad = alpha_deg * params.degree_to_radian;
CL = params.CL0 + params.lift_curve_slope * alpha_rad;
CD = params.CD0 + CL^2 / (params.pi * params.oswald_efficiency * AR);
LD = CL / CD;
end

function ratio = glide_ratio_surface(alpha_deg, V, params, AR)
alpha_rad = alpha_deg * params.degree_to_radian;
CL = params.CL0 + params.lift_curve_slope * alpha_rad;
rho = density_ode(params.h0, params);
L = 0.5 * rho * V^2 * params.wing_area * CL;
CD = params.CD0 + CL^2 / (params.pi * params.oswald_efficiency * AR);
D = 0.5 * rho * V^2 * params.wing_area * CD;
ratio = L / D;
end
