function legacy_tw(gendir)
% The legacy twister seedings rand('twister', 0) and rand('twister', 5489) (the MATLAB 7.4 - 7.x syntax) before the
% prob_2_4_<flag> generator calls; prints the generator's optimal value b'*y.
addpath(gendir);
for st = [0 5489]
  for flag = [0 1]
    rand('twister', st); %#ok<RAND>
    [A, b, C, X, y] = genHardSDP(200, 400, 200, 100, 100, flag); %#ok<ASGLU>
    fprintf('legacy twister %d flag %d: b''y = %.12g\n', st, flag, b'*y);
  end
end
end
