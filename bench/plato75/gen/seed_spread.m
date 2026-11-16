function seed_spread(seeds, gendir)
% The spread of the generator's optimal value b'*y over random streams: for each seed, rng(seed, 'twister') and the
% prob_2_4_0 / prob_2_4_1 calls of genHardSDP (each from the same seed). Also the legacy generators of old MATLAB
% versions (seed -1: rand('state',0), the MATLAB 5-7.3 default; seed -2: rand('seed',0), the MATLAB 4 generator).
addpath(gendir);
for s = seeds
  for flag = [0 1]
    if s == -1, rand('state', 0); elseif s == -2, rand('seed', 0); else, rng(s, 'twister'); end %#ok<RAND>
    [A, b, C, X, y, Z, status] = genHardSDP(200, 400, 200, 100, 100, flag); %#ok<ASGLU>
    fprintf('seed %d flag %d: b''y = %.12g  trace(X) = %.6g  y(2) = %.6g  b(2) = %.6g\n', s, flag, b'*y, trace(X), y(2), b(2));
  end
end
end
