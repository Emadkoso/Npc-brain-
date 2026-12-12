// Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. Licensed under the Apache License, Version 2.0.

using UnityEditor;
using UnityEngine;

namespace Sentience.CognitiveAI.Editor
{
    [CustomEditor(typeof(SentienceAgent))]
    public class SentienceAgentEditor : UnityEditor.Editor
    {
        public override void OnInspectorGUI()
        {
            DrawDefaultInspector();
            var agent = (SentienceAgent)target;
            if (Application.isPlaying && agent.Brain != null)
            {
                EditorGUILayout.Space();
                EditorGUILayout.LabelField("SENTIENCE Live Telemetry", EditorStyles.boldLabel);
                EditorGUILayout.LabelField("Beliefs Stored", agent.Brain.Beliefs.Cells.Count.ToString());
                EditorGUILayout.LabelField("Deceptions Detected", agent.Brain.Beliefs.DeceptionsDetected.ToString());
                EditorGUILayout.LabelField("Confidence", agent.Brain.Homeostasis.State.Confidence.ToString("F2"));
                EditorGUILayout.LabelField("Stress", agent.Brain.Homeostasis.State.Stress.ToString("F2"));
                EditorGUILayout.LabelField("Uncertainty", agent.Brain.Homeostasis.State.Uncertainty.ToString("F2"));
                EditorGUILayout.LabelField("Last Tick (ms)", agent.Brain.LastTickTimeMs.ToString("F3"));
            }
        }
    }
}
