using System;
using System.Diagnostics;
using System.IO;
using UnityEngine;

namespace SentienceSDK {
    public class SentienceBridge : MonoBehaviour {
        public string pythonPath = "python3";
        public string runnerScript = "integrations/python_headless/runner.py";
        private Process _proc;
        private StreamWriter _stdin;
        private StreamReader _stdout;

        void Start() {
            var psi = new ProcessStartInfo {
                FileName = pythonPath,
                Arguments = runnerScript,
                UseShellExecute = false,
                RedirectStandardInput = true,
                RedirectStandardOutput = true,
                CreateNoWindow = true
            };
            _proc = Process.Start(psi);
            _stdin = _proc.StandardInput;
            _stdout = _proc.StandardOutput;
        }

        public string StepBrainJson(string observationJson) {
            if (_proc == null || _proc.HasExited) return "{}";
            _stdin.WriteLine(observationJson);
            _stdin.Flush();
            return _stdout.ReadLine() ?? "{}";
        }

        void OnDestroy() {
            if (_proc != null && !_proc.HasExited) _proc.Kill();
        }
    }
}
