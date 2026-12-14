

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%%%%code to inspect .xdf file after downloading matlab package, to see # of
%%%%streams and basic traits of the recording

% XDF file to load
xdf_file = '/Users/ky374/Desktop/BERGXDF/261119testingberg.xdf';

% Load XDF file
streams = load_xdf(xdf_file);

fprintf('Number of streams found: %d\n\n', length(streams));

for i = 1:length(streams)
    s = streams{i};

    fprintf('========== Stream %d ==========\n', i);

    % Print all info fields safely
    fnames = fieldnames(s.info);

    for f = 1:length(fnames)
        val = s.info.(fnames{f});

        if ischar(val) || isstring(val)
            fprintf('  %s: %s\n', fnames{f}, string(val));

        elseif isnumeric(val)
            fprintf('  %s: %s\n', fnames{f}, num2str(val));

        elseif isstruct(val)
            fprintf('  %s: [struct]\n', fnames{f});

        else
            fprintf('  %s: [%s]\n', fnames{f}, class(val));
        end
    end

    % Print data information
    fprintf('\n  --- Data ---\n');

    if iscell(s.time_series)

        % String or marker stream
        fprintf('  Type: string/marker\n');
        fprintf('  Samples: %d\n', numel(s.time_series));
        fprintf('  First 10 values:\n');

        for j = 1:min(10, numel(s.time_series))
            val = s.time_series{j};

            if iscell(val)
                val = val{1};
            end

            if ~isempty(s.time_stamps)
                fprintf('    t=%.3f: %s\n', ...
                    s.time_stamps(j), string(val));
            else
                fprintf('    %s\n', string(val));
            end
        end

    else

        % Numeric stream
        [nch, nsamp] = size(s.time_series);

        fprintf('  Type: numeric\n');
        fprintf('  Channels: %d\n', nch);
        fprintf('  Samples: %d\n', nsamp);

        if nsamp > 0 && ~isempty(s.time_stamps)

            fprintf('  Time range: %.3f - %.3f sec (duration: %.1f sec)\n', ...
                s.time_stamps(1), ...
                s.time_stamps(end), ...
                s.time_stamps(end) - s.time_stamps(1));

            fprintf('  First 10 samples (per channel):\n');

            ncols = min(10, nsamp);

            for ch = 1:nch
                fprintf('    Ch%d: ', ch);
                fprintf('%.4f ', s.time_series(ch, 1:ncols));
                fprintf('\n');
            end

            fprintf('  Channel means: ');
            fprintf('%.4f ', mean(s.time_series, 2));
            fprintf('\n');

            fprintf('  Channel stds:  ');
            fprintf('%.4f ', std(s.time_series, 0, 2));
            fprintf('\n');
        end
    end

    fprintf('\n\n');
end


%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Merge HR/PPG data and timestamps
%
% This assumes the HR/PPG stream is stream 2.
% Change streams{2} if the HR data is in a different stream.
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

s2 = streams{2};

% Convert timestamps to an N-by-1 column
t = s2.time_stamps(:);

% Transpose data so each row represents one sample
% Expected columns:
% 1 = PPG
% 2 = Acceleration X
% 3 = Acceleration Y
% 4 = Acceleration Z
data = s2.time_series';

% Create merged table
merged_table = table( ...
    t, ...
    data(:,1), ...
    data(:,2), ...
    data(:,3), ...
    data(:,4), ...
    'VariableNames', ...
    {'Time_s', 'PPG_mV', 'Accel_X', 'Accel_Y', 'Accel_Z'});

% Create relative HR time, beginning at zero
merged_table.RelHRtime = t - t(1);

% Move relative time directly after absolute time
merged_table = movevars( ...
    merged_table, ...
    'RelHRtime', ...
    'After', ...
    'Time_s');


%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Add MonkeyLogic event markers
%
% This assumes the marker stream is stream 1.
% Change streams{1} if the markers are in a different stream.
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

s3 = streams{1};

% Extract marker timestamps and labels
marker_times = s3.time_stamps(:);
marker_labels = s3.time_series(:);

% Unwrap nested cells
for k = 1:numel(marker_labels)
    if iscell(marker_labels{k})
        marker_labels{k} = marker_labels{k}{1};
    end
end

% Convert marker labels to strings
marker_labels = string(marker_labels);

% Initialize empty marker column
ML_marker = strings(height(merged_table), 1);

% Main HR/PPG timestamps
t_main = merged_table.Time_s;

% Map each marker to the nearest HR/PPG sample
for i = 1:length(marker_times)

    [~, idx] = min(abs(t_main - marker_times(i)));

    if ML_marker(idx) == ""
        ML_marker(idx) = marker_labels(i);
    else
        % Combine labels if multiple markers map to the same sample
        ML_marker(idx) = ML_marker(idx) + " | " + marker_labels(i);
    end
end

% Add marker column directly after absolute time
merged_table.ML_marker = ML_marker;

merged_table = movevars( ...
    merged_table, ...
    'ML_marker', ...
    'After', ...
    'Time_s');

% Open table in MATLAB's Variable Editor
openvar('merged_table');


%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Save the completed table
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

% Get the folder and filename from the original XDF filepath
[folder, original_filename, ~] = fileparts(xdf_file);

% Add "try" before the original filename
output_base_name = ['try' original_filename];

% Create full output paths
%mat_output_file = fullfile(folder, [output_base_name '.mat']);
csv_output_file = fullfile(folder, [output_base_name '.csv']);

% Save as both MATLAB and CSV files
%save(mat_output_file, 'merged_table');
writetable(merged_table, csv_output_file);

% Display saved file locations
%fprintf('MAT file saved as:\n%s\n\n', mat_output_file);
fprintf('CSV file saved as:\n%s\n', csv_output_file);