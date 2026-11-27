function sensed = sense(measurement, time, params, prior_sense)
% SENSE: Cognitive input stage; reads flight measurements with registry delay/noise settings.
if nargin < 4
    prior_sense = measurement;
end

% Differential calculus: sensor delay state is an exponential lag, with sinusoidal noise.
raw_noise = params.sensor_noise * sin(time / max(params.sensor_delay, eps));
lag = exp(-time / max(params.sensor_delay, eps));
if isstruct(prior_sense)
    prior_sense = [prior_sense.V; prior_sense.h; prior_sense.gamma; prior_sense.dVdt; prior_sense.dhdt];
end

sensed = struct();
sensed.V = lag * measurement.V + (1 - lag) * prior_sense(1) + raw_noise;
sensed.h = lag * measurement.h + (1 - lag) * prior_sense(2);
sensed.gamma = lag * measurement.gamma + (1 - lag) * prior_sense(3) + raw_noise * 0;
sensed.dVdt = lag * measurement.dVdt + (1 - lag) * prior_sense(4);
sensed.dhdt = lag * measurement.dhdt + (1 - lag) * prior_sense(5);
end
