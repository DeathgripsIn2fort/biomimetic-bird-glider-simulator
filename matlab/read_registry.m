function params = read_registry(overrides)
% READ_REGISTRY: Load registry values for all MATLAB physics and controller calls.
if nargin < 1
    overrides = struct();
end

matlab_dir = fileparts(mfilename('fullpath'));
project_dir = fileparts(matlab_dir);
registry = jsondecode(fileread(fullfile(project_dir, 'variables.json')));
params = struct();

for i = 1:numel(registry)
    if iscell(registry)
        entry = registry{i};
    else
        entry = registry(i);
    end
    params.(entry.id) = entry.default;
    if isfield(overrides, entry.id)
        params.(entry.id) = overrides.(entry.id);
    end
end

if params.wing_area <= 0
    error('Wing area must be greater than zero.');
end
if params.mass <= 0
    error('Mass must be greater than zero.');
end
if params.wingspan <= 0
    error('Wingspan must be greater than zero.');
end
if params.scale_height == 0
    error('Air-density scale height cannot be zero.');
end
end
