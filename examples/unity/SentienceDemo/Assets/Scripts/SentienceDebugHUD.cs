// Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. Licensed under the Apache License, Version 2.0.

using UnityEngine;

namespace Sentience.Demo
{
    /// <summary>
    /// On-screen cognitive debug HUD displaying each NPC's beliefs, uncertainty,
    /// selected goal, planned action, and recent decision history.
    /// </summary>
    public class SentienceDebugHUD : MonoBehaviour
    {
        public SentienceDemoController Controller;

        private void Awake()
        {
            if (Controller == null)
                Controller = FindObjectOfType<SentienceDemoController>();
        }

        private void OnGUI()
        {
            if (Controller == null) return;

            GUILayout.BeginArea(new Rect(12, 12, 460, Screen.height - 24), GUI.skin.box);
            GUILayout.Label($"<b>SENTIENCE v1.1 Unity Demo</b> | Step: {Controller.CurrentStep} | GateOpen: {Controller.GateOpen}");

            foreach (var npc in Controller.Npcs)
            {
                var hs = npc.Brain.Homeostasis.State;
                string act = npc.LastCommand != null ? npc.LastCommand.Action.ToString() : "N/A";
                string goal = npc.LastCommand != null ? npc.LastCommand.Subgoal : "N/A";
                GUILayout.Space(6);
                GUILayout.Label(
                    $"[{npc.Id}] Pos=({npc.Position.X},{npc.Position.Y}) Energy={npc.Energy:F0} " +
                    $"Beliefs={npc.Brain.Beliefs.Cells.Count} Unc={hs.Uncertainty:F2} Conf={hs.Confidence:F2}\n" +
                    $"Goal={goal} | Action={act} | GoalReached={npc.GoalReached}"
                );
                if (npc.DecisionHistory.Count > 0)
                {
                    GUILayout.Label("Recent: " + npc.DecisionHistory[npc.DecisionHistory.Count - 1]);
                }
            }

            GUILayout.EndArea();
        }
    }
}
