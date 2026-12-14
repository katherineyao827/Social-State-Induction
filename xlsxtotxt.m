% =========================================================
% Convert ALL .xlsx files in a folder
% into MonkeyLogic-compatible .txt files
% =========================================================

% -------- SPECIFY FOLDER PATH --------
folder_path = '/Users/ky374/Downloads/newwww';

% =========================================================
% Find all .xlsx files in folder
% =========================================================
xlsx_files = dir(fullfile(folder_path, '*.xlsx'));

% =========================================================
% Loop through each Excel file
% =========================================================
for k = 1:length(xlsx_files)

    % Full path to current Excel file
    input_file = fullfile(folder_path, xlsx_files(k).name);

    % Get filename without extension
    [~, base_name, ~] = fileparts(xlsx_files(k).name);

    % Create output .txt path
    output_file = fullfile(folder_path, [base_name '.txt']);

    % Read Excel file as raw cells
    C = readcell(input_file);

    % Write tab-delimited TXT
    writecell(C, output_file, ...
        'Delimiter', '\t');

    fprintf('Converted:\n%s\n->\n%s\n\n', ...
        input_file, output_file);

end

fprintf('DONE: Converted %d files.\n', length(xlsx_files));