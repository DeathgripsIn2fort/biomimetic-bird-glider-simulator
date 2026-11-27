function result = optimal_glide(params)
% Derivative optimisation: solve d(CL/CD)/dCL = 0 and numerical maximum.
if nargin < 1
    params = read_registry();
end

AR = params.wingspan^2 / params.wing_area;
induced_drag_factor = 1 / (params.pi * params.oswald_efficiency * AR);
CL_star = sqrt(params.CD0 / induced_drag_factor);
alpha_star_rad = (CL_star - params.CL0) / params.lift_curve_slope;
alpha_star = alpha_star_rad / params.degree_to_radian;

objective = @(alpha_deg) -lift_to_drag(alpha_deg, params, AR);
[numerical_alpha_star, negative_LD] = fminbnd(objective, -params.stall_angle, params.stall_angle);

result = struct();
result.alpha_star = alpha_star;
result.numerical_alpha_star = numerical_alpha_star;
result.alpha_error = abs(alpha_star - numerical_alpha_star);
result.numerical_LD = -negative_LD;
end

function LD = lift_to_drag(alpha_deg, params, AR)
alpha_rad = alpha_deg * params.degree_to_radian;
CL = params.CL0 + params.lift_curve_slope * alpha_rad;
CD = params.CD0 + CL^2 / (params.pi * params.oswald_efficiency * AR);
LD = CL / CD;
end
