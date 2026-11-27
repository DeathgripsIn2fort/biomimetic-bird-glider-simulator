function rho = density_ode(h, params)
% Density ODE: Derivative of air density with respect to altitude.
[~, rho_values] = ode45(@(height, rho) -rho / params.scale_height, ...
    [0, h], params.rho0, odeset('RelTol', params.ode_rel_tol, ...
    'AbsTol', params.ode_abs_tol));
rho = rho_values(end);
end
