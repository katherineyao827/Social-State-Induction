%% Scene selection task for social state induction project - Robert, Kat, Taylor
% 1. Monkey is presented with two still images
% 2. Monkey fixates on one image, movie from image plays
% 3. reward and long ITI
% 4. Physiological data recorded during ITI for later model training
%
% MODIFIED for wall-clock timestamp logging + bhv2 nested-field persistence.
% Each behavioral event is logged to TWO sinks:
%   - the per-session wall-clock CSV (via ml_wall_clock_log)
%   - a per-trial struct array stored to data(t).UserVars.trial_events via bhv_variable

% --------------------------
% Behavior & Error Codes
% --------------------------
bhv_code(01,'ITIStart', 02,'ITIEnd', 03,'FixCue', 04,'InitiateTrial', 05,'SymbolStart', ...
         51, 'Pro/Nat Fix', 52, 'Pro/Nat Break', 53, 'Ant/Car Fix',  54, 'Ant/Car Break', 06,'InitiateMovie', 07,'MovieStart', 08,'MovieEnd', 10,'RewardStart', 11,'BreakStart');

trialerror(0,'Scene Fix', 1,'No FixCue', 2,'Broke FixCue', 3,'No Scene Fix', 4, 'Late Scene Fix');

hotkey('x', 'escape_screen(); assignin(''caller'',''continue_'',false);');  % must press 'x' same num of times as 'eyejoytrack'

%test

%% TRAINING PARAMETERS

ITI = 4000;
wait_fixcue = 2000;
hold_fixcue = 120;
wait_scenefix = 3000;
hold_scenefix = 300;
break_time = 120000; % 120000ms = 2 min

%% WALL-CLOCK LOG INITIALIZATION (CSV side, kept exactly as before)

% persistent WALL_CLOCK_INITED
% if isempty(WALL_CLOCK_INITED)
%     try
%         bhv_dir = fileparts(MLConfig.MLPath.DataDirectory);
%     catch
%         bhv_dir = pwd;
%     end
%     wall_csv = fullfile(bhv_dir, sprintf('wall_clock_%s.csv', ...
%         datestr(now, 'yyyymmdd_HHMMSS')));
%     ml_wall_clock_log('init', wall_csv);
%     fprintf('Wall-clock log: %s\n', wall_csv);
%     WALL_CLOCK_INITED = true;
% end

%% PER-TRIAL EVENT BUFFER (bhv2 side)
% Typed-empty struct array so schema stays consistent even on zero-event trials.
trial_events = struct('event_code', {}, 'event_name', {}, 'wall_time_utc', {});

%% STIMULUS PARAMETERS
fixcue_radius = 2;
scene_win = [6 6; 6 6]; % length x height for left;right scene fixation windows; modified to fit symbol border

left_pos = [-8,0]; % was -14 when rectangle social images were there instead of symbols
right_pos = [8,0];
up_pos = [0,8];
down_pos = [0,-8];
up_right_pos   = [ 5.657,  5.657]; % eccentricity as 8 degrees for left/right/up/down
down_right_pos = [ 5.657, -5.657];
up_left_pos    = [-5.657,  5.657];
down_left_pos  = [-5.657, -5.657];

loadbar_y_offset = -2.5; % was -9 when images were opaque social scenes and not symbols
max_sx = 5.0; % was 14
dt = 8; % was 20

movie_offset = 0.75; % nudges movie 25% from symbol position. If image 8deg from center, movie is 6deg from center

fixcue   = 1;
loadbar  = 2;
imagePro = 3;
imageAnt = 4;
moviePro = 5;
movieAnt = 6;

movie_reward = 50;

%% INIT LSL MARKERS (unchanged)

persistent LSL_MARKERS
if isempty(LSL_MARKERS)
    LSL_MARKERS = ml_lsl_try_init_markers();
    if LSL_MARKERS.ok
        ml_lsl_push_marker(LSL_MARKERS, "session_start");
    end
end

if LSL_MARKERS.ok
    ml_lsl_push_marker(LSL_MARKERS, "trial_start");
    try
        ml_lsl_push_marker(LSL_MARKERS, "condition_" + string(TrialRecord.CurrentCondition));
    catch
    end
end

trial_events = append_event(trial_events, 0, ...
    sprintf('trial_start_cond_%d', TrialRecord.CurrentCondition));
% ml_wall_clock_log('event', 0, sprintf('trial_start_cond_%d', TrialRecord.CurrentCondition));


%% TRIAL AND BLOCK COUNTERS
% -- Return to pause menu counter --
% TrialRecord.Pause = false;
% if TrialRecord.CurrentTrialWithinBlock == 1
%     disp('New Block');
%     TrialRecord.User.CompletedTrials = 0;
%     TrialRecord.User.CorrectTrialsNeeded = numel(unique([TrialRecord.CurrentCondition TrialRecord.ConditionsThisBlock]));
%     disp('need', num2str(TrialRecord.User.CorrectTrialsNeeded), ' correct trials']); 
% end

% -- Tracks if breaktime is interrupted (disk flag survives 'x' abort) --
break_flag = fullfile(tempdir, 'sceneSel_break_pending.flag');
if TrialRecord.CurrentTrialWithinBlock == 1
    fid = fopen(break_flag, 'w'); fclose(fid);
    disp('New Block');
end

%%  TASK
try

% -- Step 0: Inter-block break (block start only; repeats if breaktime interrupted) --
if exist(break_flag, 'file')
    disp('Break running');
    if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "BreakStart"); end
    eventmarker(11);
    trial_events = append_event(trial_events, 11, 'BreakStart');
    t0 = trialtime;
    idle(break_time);
    if (trialtime - t0) >= break_time - 5
        delete(break_flag);   % break ran in full
    end
end

% -- Step 1: 5s "ITI" at trial start --
if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "ITIStart"); end
eventmarker(01);
trial_events = append_event(trial_events, 1, 'ITIStart');
% ml_wall_clock_log('event', 1, 'ITIStart');
idle(ITI);
eventmarker(02);
trial_events = append_event(trial_events, 2, 'ITIEnd');
% ml_wall_clock_log('event', 2, 'ITIEnd');
if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "ITIEnd"); end


% -- Step 2: Fix cue --
if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "FixCue_on"); end
toggleobject(fixcue, 'eventmarker', 03);
trial_events = append_event(trial_events, 3, 'FixCue');
% ml_wall_clock_log('event', 3, 'FixCue');

ontarget = eyejoytrack('acquirefix', fixcue, fixcue_radius, wait_fixcue);

if ~ontarget
    trialerror(1);
    toggleobject(fixcue);
    if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "FixCue_no_acquire"); end
    trial_events = append_event(trial_events, 1, 'FixCue_no_acquire');
    % ml_wall_clock_log('event', 1, 'FixCue_no_acquire');
    rt_fixcue = NaN;
    % ml_wall_clock_log('trial_meta', TrialRecord.CurrentTrialNumber, TrialRecord.CurrentCondition, 1);
    if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "trial_end"); end
    bhv_variable('trial_events', trial_events);   % save before returning
    return
end

ontarget = eyejoytrack('holdfix', fixcue, fixcue_radius, hold_fixcue);
if ~ontarget
    trialerror(2);
    toggleobject(fixcue);
    if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "FixCue_broke_hold"); end
    trial_events = append_event(trial_events, 2, 'FixCue_broke_hold');
    % ml_wall_clock_log('event', 2, 'FixCue_broke_hold');
    rt_fixcue = NaN;
    % ml_wall_clock_log('trial_meta', TrialRecord.CurrentTrialNumber, TrialRecord.CurrentCondition, 2);
    if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "trial_end"); end
    bhv_variable('trial_events', trial_events);   % save before returning
    return
end

toggleobject(fixcue, 'eventmarker', 04);
trial_events = append_event(trial_events, 4, 'InitiateTrial');
% ml_wall_clock_log('event', 4, 'InitiateTrial');
if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "InitiateTrial"); end


% -- Step 3: Scene Selection via symbol choice --
layout = randi(8);
switch layout
    case 1
        reposition_object(imagePro, left_pos);
        reposition_object(imageAnt, right_pos);
        pro_pos = left_pos;
        ant_pos = right_pos;

    case 2
        reposition_object(imagePro, right_pos);
        reposition_object(imageAnt, left_pos);
        pro_pos = right_pos;
        ant_pos = left_pos;

    case 3
        reposition_object(imagePro, up_pos);
        reposition_object(imageAnt, down_pos);
        pro_pos = up_pos;
        ant_pos = down_pos;

    case 4
        reposition_object(imagePro, down_pos);
        reposition_object(imageAnt, up_pos);
        pro_pos = down_pos;
        ant_pos = up_pos;
    case 5
        reposition_object(imagePro, up_right_pos);
        reposition_object(imageAnt, down_left_pos);
        pro_pos = up_right_pos;
        ant_pos = down_left_pos;   
    case 6
        reposition_object(imagePro, down_left_pos);
        reposition_object(imageAnt, up_right_pos);
        pro_pos = down_left_pos;
        ant_pos = up_right_pos;
    case 7
        reposition_object(imagePro, up_left_pos);
        reposition_object(imageAnt, down_right_pos);
        pro_pos = up_left_pos;
        ant_pos = down_right_pos;   
    case 8
        reposition_object(imagePro, down_right_pos);
        reposition_object(imageAnt, up_left_pos);
        pro_pos = down_right_pos;
        ant_pos = up_left_pos;
end

toggleobject([imagePro imageAnt], 'eventmarker', 05);
trial_events = append_event(trial_events, 5, 'SymbolStart');
% ml_wall_clock_log('event', 5, 'SymbolStart');
if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "ImageStart"); end

t_start = trialtime;   % ms since trial start; reference for wait_scenefix timer

while true
    remaining = wait_scenefix - (trialtime - t_start); % remaining time to make choice
    if remaining <= 0
        ontarget = 0;
    else
        [ontarget,~] = eyejoytrack('acquirefix', [imagePro imageAnt], scene_win, remaining);
    end

    if ~ontarget
        trialerror(3);
        toggleobject([imagePro imageAnt loadbar], 'status', 'off');
        if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "SceneFix_no_acquire"); end
        trial_events = append_event(trial_events, 3, 'SceneFix_no_acquire');
        % ml_wall_clock_log('event', 3, 'SceneFix_no_acquire');
        % ml_wall_clock_log('trial_meta', TrialRecord.CurrentTrialNumber, TrialRecord.CurrentCondition, 3);
        if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "trial_end"); end
        bhv_variable('trial_events', trial_events);   % save before returning
        return
    end

    switch ontarget
        case 1
            eventmarker(51);
            fix_image = imagePro;
            bar_pos   = [pro_pos(1) pro_pos(2) + loadbar_y_offset];
            if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "Choice_pro"); end
            trial_events = append_event(trial_events, 0, 'Choice_pro');
            % ml_wall_clock_log('event', 0, 'Choice_pro');
        case 2
            eventmarker(53);
            fix_image = imageAnt;
            bar_pos   = [ant_pos(1) ant_pos(2) + loadbar_y_offset];
            if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "Choice_ant"); end
            trial_events = append_event(trial_events, 0, 'Choice_ant');
            % ml_wall_clock_log('event', 0, 'Choice_ant');
    end

    reposition_object(loadbar, bar_pos);
    rescale_object(loadbar, [1 1]);
    toggleobject(loadbar,'status','on');

    held_ms = 0;
    broke   = false;
    while held_ms < hold_scenefix
        if (trialtime - t_start) >= wait_scenefix
            break                     % hard wall hit mid-hold -> late hold
        end
        [ok,~] = eyejoytrack('holdfix', fix_image, scene_win, dt);
        if ~ok
            if fix_image == imagePro
                eventmarker(52);
            else
                eventmarker(54);
            end
            toggleobject(loadbar,'status','off');
            if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "SceneFix_broke_hold"); end
            trial_events = append_event(trial_events, 0, 'SceneFix_broke_hold');
            % ml_wall_clock_log('event', 0, 'SceneFix_broke_hold');
            broke = true;
            break
        end
        held_ms = held_ms + dt;
        sx = 1 + (held_ms/hold_scenefix) * (max_sx - 1);
        if sx > max_sx, sx = max_sx; end
        rescale_object(loadbar, [sx 1]);
    end

    if held_ms >= hold_scenefix
        eventmarker(06);
        if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "SceneFix_complete"); end
        trial_events = append_event(trial_events, 0, 'SceneFix_complete');
        % ml_wall_clock_log('event', 0, 'SceneFix_complete');
        break
    end

    % Fixates but timer for wait_scenefix runs out before hold_scenefix successful
    if ~broke && held_ms < hold_scenefix
        trialerror(4); % used to be lumped into trialerror 3 before 11/13/2026
        toggleobject([imagePro imageAnt loadbar], 'status', 'off');
        if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "SceneFix_late_hold"); end
        trial_events = append_event(trial_events, 3, 'SceneFix_late_hold');
        % ml_wall_clock_log('event', 3, 'SceneFix_late_hold');
        % ml_wall_clock_log('trial_meta', TrialRecord.CurrentTrialNumber, TrialRecord.CurrentCondition, 3);
        if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "trial_end"); end
        bhv_variable('trial_events', trial_events);   % save before returning
        return
    end
end

trialerror(0);
toggleobject([imagePro imageAnt loadbar], 'status', 'off');
% TrialRecord.User.CompletedTrials = TrialRecord.User.CompletedTrials + 1; % need only with pause menu


% -- Step 4: Movie Viewing --
switch ontarget
    case 1
        held_movie = moviePro;
        movie_pos = pro_pos * movie_offset; % change to [0.0] for movie in center of screen
    case 2
        held_movie = movieAnt;
        movie_pos = ant_pos * movie_offset;
end
reposition_object(held_movie, movie_pos);

if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "MovieStart"); end
toggleobject(held_movie, 'status', 'on', 'eventmarker', 07);
trial_events = append_event(trial_events, 7, 'MovieStart');
% ml_wall_clock_log('event', 7, 'MovieStart');

movie_dur = get_object_duration(held_movie);
if isempty(movie_dur) || movie_dur <= 0
    movie_dur = 5000;
end
idle(movie_dur);

toggleobject(held_movie, 'status', 'off', 'eventmarker', 08);
trial_events = append_event(trial_events, 8, 'MovieEnd');
% ml_wall_clock_log('event', 8, 'MovieEnd');
if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "MovieEnd"); end

if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "RewardStart"); end
trial_events = append_event(trial_events, 10, 'RewardStart');
% ml_wall_clock_log('event', 10, 'RewardStart');
goodmonkey(movie_reward, 'juiceline', 'D2', 'numreward', 5, 'pausetime', 250, 'eventmarker', 10);
% ml_wall_clock_log('trial_meta', TrialRecord.CurrentTrialNumber, TrialRecord.CurrentCondition, 0);
if LSL_MARKERS.ok, ml_lsl_push_marker(LSL_MARKERS, "trial_end"); end

catch ME
    % If anything blew up mid-trial, still try to persist what we have.
    fprintf(2, 'Trial error: %s\n', ME.message);
    trial_events = append_event(trial_events, -1, ...
        sprintf('Error_%s', strrep(ME.identifier, ':', '_')));
    try
        bhv_variable('trial_events', trial_events);
    catch
    end
    rethrow(ME);
end

%% Save trial events to bhv2 (success path)
bhv_variable('trial_events', trial_events);


%% RETURN TO PAUSE MENU WHEN BLOCK COMPLETE
% Disabled for now to allow for builtin break times
% Can swap in for "END TASK" section if needed

% if TrialRecord.User.CompletedTrials >= TrialRecord.User.CorrectTrialsNeeded
%     disp('Pausing task: all conditions completed correctly once.');
%     TrialRecord.Pause = true;
%     TrialRecord.User.CompletedTrials = 0;
%     disp(['Pausing task: ', num2str(TrialRecord.User.CorrectTrialsNeeded), ' completed trials reached.']);
% end


%% Helper functions

function evs = append_event(evs, code, name)
    % Append one event record to the per-trial struct array.
    wall = char(datetime('now','TimeZone','UTC', ...
                         'Format','yyyy-MM-dd''T''HH:mm:ss.SSS''Z'''));
    new_evt = struct('event_code',    double(code), ...
                     'event_name',    char(name), ...
                     'wall_time_utc', wall);
    if isempty(evs)
        evs = new_evt;
    else
        evs(end+1) = new_evt;
    end
end

function S = ml_lsl_try_init_markers()
    S.ok = false;
    S.lib = [];
    S.outlet = [];
    try
        lib = lsl_loadlib();
        info = lsl_streaminfo(lib, ...
            'ML_Markers', 'Markers', 1, 0, 'cf_string', 'monkeylogic_markers');
        outlet = lsl_outlet(info);
        S.ok = true; S.lib = lib; S.outlet = outlet;
    catch ME
        warning("LSL marker init failed: %s", ME.message);
    end
end

function ml_lsl_push_marker(S, msg)
    if ~S.ok, return; end
    try
        ts = lsl_local_clock(S.lib);
        S.outlet.push_sample({char(msg)}, ts);
    catch ME
        warning("LSL marker push failed: %s", ME.message);
    end
end


% TIMESTAMP MAPPING trial_events name -> eventmarker / trialerror

% - trial_start_cond_N   -> no code (MonkeyLogic trial start; condition saved as data.Condition)
% - BreakStart           -> eventmarker 11 (BreakStart)
% - ITIStart             -> eventmarker 01 (ITIStart)
% - ITIEnd               -> eventmarker 02 (ITIEnd)
% - FixCue               -> eventmarker 03 (FixCue)
% - FixCue_no_acquire    -> trialerror 1 (No FixCue)
% - FixCue_broke_hold    -> trialerror 2 (Broke FixCue)
% - InitiateTrial        -> eventmarker 04 (InitiateTrial)
% - SymbolStart          -> eventmarker 05 (SymbolStart)
% - Choice_pro           -> eventmarker 51 (Pro/Nat Fix), sent on every look
% - Choice_ant           -> eventmarker 52 (Ant/Car Fix), sent on every look
% - SceneFix_broke_hold  -> eventmarker 53 (Pro/Nat Break) or 54 (Ant/Car Break)
% - SceneFix_complete    -> eventmarker 06 (InitiateMovie)
% - SceneFix_no_acquire  -> trialerror 3 (No Scene Fix)
% - SceneFix_late_hold   -> trialerror 4 (Late Scene Fix)
% - MovieStart           -> eventmarker 07 (MovieStart)
% - MovieEnd             -> eventmarker 08 (MovieEnd)
% - RewardStart          -> eventmarker 10 (RewardStart)
% - Error_<id>           -> no code (logged only if the timing script crashes)
% - successful trial     -> trialerror 0 (Scene Fix)