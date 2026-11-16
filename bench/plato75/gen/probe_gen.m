function probe_gen(flags, gendir)
% Replays the random draws of PLATO's prob_2_4_<flag>.m (plato.asu.edu/ftp/sdp/) in this MATLAB session, without
% writing the data files: for each flag in FLAGS (in order, in the SAME session), the generator genHardSDP.m
% (Wei & Wolkowicz) is called exactly as the PLATO script calls it (m=200, n=400, gap=200, NoP=100, NoD=100), and the
% generator's optimal value b'*y, <C,X> and SHA-256 hashes of the SeDuMi data (At, b, c) are printed.
% A fresh session per flag reproduces "each script run in a new MATLAB"; flags = [0 1] in one session reproduces
% "prob_2_4_1.m run after prob_2_4_0.m in the same session".
% usage (shell): matlab -batch "addpath('<this dir>'); probe_gen([0], '<dir with genHardSDP.m>')"
addpath(gendir);
s = rng;   % reading the state does not draw
fprintf('probe: MATLAB %s, rng %s seed %d at entry\n', version, s.Type, s.Seed);
for flag = flags
  m = 200; n = 400; dualHasInteriorFlag = flag;
  NoP = 100; NoD = 100; gap = 200;
  while (NoP*NoD == 0)   % as in the PLATO script (never entered with these values)
    gap = round(rand*n); NoP = round(rand*(n-gap)); NoD = n-gap-NoP;
  end
  [A, b, C, X, y, Z, status] = genHardSDP(m, n, gap, NoP, NoD, dualHasInteriorFlag);
  c = reshape(C, n*n, 1);
  AT = zeros(m, n*n);
  for i = 1:m
    AT(i,:) = reshape(A{i}, 1, n*n);
  end
  fprintf('probe flag %d: status %d  b''y = %.17g  <C,X> = %.17g  sum|y| = %.17g\n', flag, status, b'*y, sum(sum(C.*X)), sum(abs(y)));
  fprintf('probe flag %d: sha256 At %s  b %s  c %s\n', flag, h(AT), h(b), h(c));
  fprintf('probe flag %d: max|A1-A1''| = %.3g  max|C-C''| = %.3g  min eig(X) = %.3g  min eig(Z) = %.3g  norm(Z*X,''fro'') = %.3g\n', ...
          flag, max(max(abs(A{1}-A{1}'))), max(max(abs(C-C'))), min(eig((X+X')/2)), min(eig((Z+Z')/2)), norm(Z*X, 'fro'));
end
end

function s = h(x)
md = java.security.MessageDigest.getInstance('SHA-256');
md.update(typecast(x(:), 'uint8'));
d = typecast(md.digest(), 'uint8');
s = lower(reshape(dec2hex(d, 2)', 1, []));
end
