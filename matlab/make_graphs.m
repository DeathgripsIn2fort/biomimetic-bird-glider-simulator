function result = make_graphs()
% MAKE_GRAPHS: Generate six MATLAB PNG figures and return browser-ready base64 data.
params = read_registry();
project_dir = fileparts(fileparts(mfilename('fullpath')));
output_dir = fullfile(project_dir, 'static', 'generated');
if ~exist(output_dir, 'dir')
    mkdir(output_dir);
end

time = 0;
state = [params.starting_x; params.h0; params.V0; params.gamma0 * params.degree_to_radian];
trajectory_time = time;
trajectory_state = state';

while state(2) > params.ground_height && time < params.max_flight_time
    window = step_simulation(time, state, struct());
    time = window.time_final;
    state = window.state_final;
    trajectory_time = [trajectory_time, window.time];
    trajectory_state = [trajectory_state; window.state'];
end

names = {'trajectory', 'ld_vs_alpha', 'energy_balance', 'phase_portrait', ...
    'hessian_contour', 'wind_vector_field'};

figure('Visible', 'off');
plot(trajectory_state(:,1), trajectory_state(:,2), 'c-', 'LineWidth', 2);
yline(params.ground_height, 'g-', 'Ground', 'LineWidth', 2);
xlabel('Horizontal distance (m)');
ylabel('Altitude (m)');
title('Controlled trajectory');
grid on;

figure('Visible', 'off');
alpha_values = linspace(-params.stall_angle, params.stall_angle, round(params.graph_point_count));
AR = params.wingspan^2 / params.wing_area;
LD_values = zeros(size(alpha_values));
for i = 1:numel(alpha_values)
    alpha_rad = alpha_values(i) * params.degree_to_radian;
    CL = params.CL0 + params.lift_curve_slope * alpha_rad;
    CD = params.CD0 + CL^2 / (params.pi * params.oswald_efficiency * AR);
    LD_values(i) = CL / CD;
end
optimum = optimal_glide(params);
plot(alpha_values, LD_values, 'c-', 'LineWidth', 2);
xlabel('Angle of attack (deg)');
ylabel('L/D');
title('Lift-to-drag ratio');
hold on;
plot(optimum.alpha_star, optimum.numerical_LD, 'ro', 'MarkerSize', 8, 'LineWidth', 2);
legend('L/D', 'Optimum', 'Location', 'best');
grid on;

figure('Visible', 'off');
energy = params.mass * params.gravity * trajectory_state(:,2) + ...
    0.5 * params.mass * trajectory_state(:,3).^2;
plot(trajectory_time, energy, 'm-', 'LineWidth', 2);
xlabel('Time (s)');
ylabel('Mechanical energy (J)');
title('Energy balance');
grid on;

figure('Visible', 'off');
plot(trajectory_state(:,3), trajectory_state(:,4) / params.degree_to_radian, 'c-', 'LineWidth', 2);
xlabel('Airspeed (m/s)');
ylabel('Flight path angle (deg)');
title('Phase portrait');
grid on;

figure('Visible', 'off');
alpha_axis = linspace(-params.stall_angle, params.stall_angle, round(sqrt(params.graph_point_count)));
V_axis = linspace(params.V0 / params.pi, params.V0 * params.pi, round(sqrt(params.graph_point_count)));
[ALPHA, VEL] = meshgrid(alpha_axis, V_axis);
GLIDE = zeros(size(ALPHA));
rho = params.rho0 * exp(-params.h0 / params.scale_height);
for i = 1:numel(ALPHA)
    alpha_rad = ALPHA(i) * params.degree_to_radian;
    CL = params.CL0 + params.lift_curve_slope * alpha_rad;
    CD = params.CD0 + CL^2 / (params.pi * params.oswald_efficiency * AR);
    L = 0.5 * rho * VEL(i)^2 * params.wing_area * CL;
    D = 0.5 * rho * VEL(i)^2 * params.wing_area * CD;
    GLIDE(i) = L / D;
end
contourf(ALPHA, VEL, GLIDE, 16);
hold on;
plot(optimum.alpha_star, params.V0, 'r*', 'MarkerSize', 12);
xlabel('Angle of attack (deg)');
ylabel('Airspeed (m/s)');
title('Glide-ratio Hessian/contour surface');
colorbar;

figure('Visible', 'off');
x_axis = linspace(params.starting_x, max(params.starting_x + params.wingspan * 20, max(trajectory_state(:,1))), round(sqrt(params.graph_point_count)));
h_axis = linspace(params.ground_height, params.h0, round(sqrt(params.graph_point_count)));
[X_FIELD, H_FIELD] = meshgrid(x_axis, h_axis);
wind_x = params.Wx * ones(size(X_FIELD));
wind_h = params.Wh * ones(size(H_FIELD));
quiver(X_FIELD, H_FIELD, wind_x, wind_h, 'b');
hold on;
plot(trajectory_state(:,1), trajectory_state(:,2), 'c-', 'LineWidth', 2);
xlabel('Horizontal distance (m)');
ylabel('Altitude (m)');
title('Wind vector field and flight path');
axis tight;

figure_handles = findobj('Type','figure');
result = struct();
for i = 1:numel(names)
    figure_index = i;
    figure(figure_index);
    file_path = fullfile(output_dir, [names{i}, '.png']);
    print('-dpng', sprintf('-r%d', round(params.graph_dpi)), file_path);
    fid = fopen(file_path, 'rb');
    bytes = fread(fid, '*uint8');
    fclose(fid);
    encoded = matlab.net.base64encode(bytes);
    result.(names{i}) = encoded;
end
close(figure_handles);
end
