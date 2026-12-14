%%%%%preparing converted .mat file from .bhv file to a .csv file for all
%%%%%.mat files in a folder, and only keeping successful trials. Then
%%%%%merging these .csv files into one big file for analyses
folder_path = '/Users/ky374/Downloads/bergg';

% Find all .mat files in the folder
mat_files = dir(fullfile(folder_path, '*.mat'));

for f = 1:length(mat_files)

    % Full path to current .mat file
    mat_path = fullfile(folder_path, mat_files(f).name);

    % Load the file
    S = load(mat_path);

    % Skip file if it does not contain variable 'data'
    if ~isfield(S, 'data')
        warning('Skipping %s because it does not contain variable "data".', mat_files(f).name);
        continue;
    end

    data = S.data;

    % Only keep successful trials where TrialError == 0
    good_data = data([data.TrialError] == 0);

    % Initialize new field
    [good_data.MovieResult] = deal("");

    for t = 1:length(good_data)
        status = good_data(t).ObjectStatusRecord.Status;

        col6_has_one = any(status(:,5) == 1);
        col7_has_one = any(status(:,6) == 1);

        if col6_has_one && ~col7_has_one
            good_data(t).MovieResult = "pro_movie_played";
        elseif col7_has_one && ~col6_has_one
            good_data(t).MovieResult = "ant_movie_played";
        else
            good_data(t).MovieResult = "ERROR_check_trial";
        end
    end

    % Extract data into table
    T = table;
    T.Trial = [good_data.Trial]';
    T.Block = [good_data.Block]';
    T.Condition = [good_data.Condition]';
    T.MovieResult = string({good_data.MovieResult})';

    % Build output CSV name from input MAT name
    [~, base_name, ~] = fileparts(mat_files(f).name);
    csv_name = [base_name '_SimpleAnalysis.csv'];
    csv_path = fullfile(folder_path, csv_name);

    % Write table
    writetable(T, csv_path);

    fprintf('Saved: %s\n', csv_path);
end

%% After .csv files have been made, combine all of them together to then use with Python

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

% Get all CSV files
csv_files = dir(fullfile(folder_path, '*.csv'));

% Keep only your SimpleAnalysis CSVs if needed
csv_files = csv_files(contains({csv_files.name}, '_SimpleAnalysis'));

% Extract a sortable number from each filename
sort_nums = zeros(length(csv_files), 1);

for f = 1:length(csv_files)
    fname = csv_files(f).name;

    % Get first number found in filename
    token = regexp(fname, '\d+', 'match');

    if ~isempty(token)
        sort_nums(f) = str2double(token{1});
    else
        sort_nums(f) = inf; % put files with no number at end
    end
end

% Sort files by extracted number
[~, sort_idx] = sort(sort_nums);
csv_files = csv_files(sort_idx);

% Merge all files
all_data = table;

for f = 1:length(csv_files)

    % Full path
    csv_path = fullfile(folder_path, csv_files(f).name);

    % Read current file
    T = readtable(csv_path);

    % Add SourceFile column (without .csv)
    [~, base_name, ~] = fileparts(csv_files(f).name);
    T.SourceFile = repmat(string(base_name), height(T), 1);

    % Add day column
    T.day = repmat(f, height(T), 1);

    % Append while preserving row order within file
    all_data = [all_data; T];
end

% Optional: move day and SourceFile to front
all_data = movevars(all_data, {'day','SourceFile'}, 'Before', 1);

% Write merged CSV
output_path = fullfile(folder_path, 'new_SimpleAnalysis_Merged.csv');
writetable(all_data, output_path);

fprintf('Merged file saved to: %s\n', output_path);