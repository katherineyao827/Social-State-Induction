%this is a super robust way to loop through a bunch of xdf files in a
%folder, determine which stream is HR vs ML markers, and put them in one
%sheet

input_folder = '/Users/ky374/Desktop/BERGXDF';
output_folder = '/Users/ky374/Desktop/BERGXDF';

if ~exist(output_folder, 'dir')
    mkdir(output_folder);
end

xdf_files = dir(fullfile(input_folder, '*.xdf'));

for f = 1:length(xdf_files)

    xdf_path = fullfile(input_folder, xdf_files(f).name);
    fprintf('\nProcessing: %s\n', xdf_files(f).name);

    streams = load_xdf(xdf_path);

    % ---------------- AUTO-DETECT STREAMS ----------------
    numeric_stream_idx = [];
    marker_stream_idx = [];

    for i = 1:length(streams)
        if iscell(streams{i}.time_series)
            marker_stream_idx = i;
        else
            [nch, ~] = size(streams{i}.time_series);

            % HR/PPG stream should have 4 channels: PPG + accel x/y/z
            if nch == 4
                numeric_stream_idx = i;
            end
        end
    end

    if isempty(numeric_stream_idx) || isempty(marker_stream_idx)
        warning('Skipping %s: could not find both numeric and marker streams.', xdf_files(f).name);
        continue
    end

    s_hr = streams{numeric_stream_idx};
    s_ml = streams{marker_stream_idx};

    % ---------------- HR / PPG DATA ----------------
    t = s_hr.time_stamps(:);
    data = s_hr.time_series';  % samples x channels

    merged_table = table( ...
        t, ...
        data(:,1), ...
        data(:,2), ...
        data(:,3), ...
        data(:,4), ...
        'VariableNames', {'Time_s', 'PPG_mV', 'Accel_X', 'Accel_Y', 'Accel_Z'} ...
    );

    merged_table.RelHRtime = t - t(1);
    merged_table = movevars(merged_table, 'RelHRtime', 'After', 'Time_s');

    % ---------------- ML MARKERS ----------------
    marker_times = s_ml.time_stamps(:);
    marker_labels = s_ml.time_series(:);

    for k = 1:numel(marker_labels)
        if iscell(marker_labels{k})
            marker_labels{k} = marker_labels{k}{1};
        end
    end

    marker_labels = string(marker_labels);

    ML_marker = strings(height(merged_table), 1);
    t_main = merged_table.Time_s;

    for i = 1:length(marker_times)
        [~, idx] = min(abs(t_main - marker_times(i)));

        if ML_marker(idx) == ""
            ML_marker(idx) = marker_labels(i);
        else
            ML_marker(idx) = ML_marker(idx) + " | " + marker_labels(i);
        end
    end

    merged_table.ML_marker = ML_marker;
    merged_table = movevars(merged_table, 'ML_marker', 'After', 'Time_s');

    % ---------------- SAVE CSV ----------------
    [~, base_name, ~] = fileparts(xdf_files(f).name);
    csv_name = base_name + ".csv";
    csv_path = fullfile(output_folder, csv_name);

    writetable(merged_table, csv_path);

    fprintf('Saved: %s\n', csv_path);
end