function result = bridge_test()
% BRIDGE_TEST: Trivial MATLAB function used to prove the Python-to-MATLAB bridge.
result = struct();
result.version = version();
result.message = 'Python-to-MATLAB bridge works';
end
