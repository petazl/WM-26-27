files = dir("*.tdms");
loadfile = tdmsread(files(2).name);
data = loadfile{1};

data = addvars(data, (1:height(data))', ...
    'Before', 1, 'NewVariableNames', 'SampleID');

% plot(data.SampleID, data.("EV_Measured_Speed"), '-',Color='b');
% hold on
% plot(data.SampleID, data.SpeedMeasured,'-',Color='r');

channelName = 'EV_Phase1_Mean_Voltage';

threshold = 1.0;


% y = data{:,7};
channelIndex = find(strcmp(data.Properties.VariableNames, channelName));

if isempty(channelIndex)
    error('Channel "%s" not found in data.', channelName);
end

y = data{:,channelIndex};


active = abs(y) > threshold;

% Find transitions
transitions = diff([false; active; false]);

starts = find(transitions == 1);
ends = find(transitions == -1) - 1;

% Select even-numbered regions
buffer = 100;

selectedStarts = max(1, starts(2:2:end) - buffer);
selectedEnds = min(height(data), ends(2:2:end) + buffer);


if ~isempty(starts)

    fprintf('\nChannel: %s\n', ...
        channelName);

    disp(table(starts, ends))

end



% figure;

% for i = 1:(width(data) - 10)
%     subplot(10,10,i)
%     plot(data.SampleID(1:10:end), data{1:10:end,i+1}, '-')
%     title(data.Properties.VariableNames{i+1})
%     xlabel('SampleID')
% end

% 
% plot(data.SampleID, data{:,i},'-');
% title(data.Properties.VariableNames{i})
% xlabel('SampleID')

filteredData = data([],:);

for k = 1:length(selectedStarts)

    region = data(selectedStarts(k):selectedEnds(k),:);

    filteredData = [filteredData; region];

end


plot(filteredData.SampleID,filteredData.EV_Phase1_Mean_Voltage)