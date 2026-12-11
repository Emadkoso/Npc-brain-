using System;
using System.Runtime.InteropServices;
using NUnit.Framework;
using Sentience.CognitiveAI.Native;

namespace Sentience.CognitiveAI.Tests
{
    public class SentienceNativeInteropTests
    {
        [Test]
        public void BlittableStructSizesMatchCAbi()
        {
            Assert.AreEqual(32, Marshal.SizeOf<SentienceCellInput>());
            Assert.AreEqual(24, Marshal.SizeOf<SentienceBudgetConfig>());
        }

        [Test]
        public void NativeBrainLifecycleAndStepWorks()
        {
            SentienceBudgetConfig cfg = SentienceNative.sentience_default_config();
            IntPtr brain = SentienceNative.sentience_brain_create(42, 100.0f, ref cfg);
            Assert.AreNotEqual(IntPtr.Zero, brain);

            try
            {
                SentienceObservationInput obs = new SentienceObservationInput
                {
                    step = 1,
                    pos_x = 0,
                    pos_y = 0,
                    energy = 100.0f,
                    max_energy = 100.0f,
                    goal_x = 4,
                    goal_y = 0,
                    has_goal = 1,
                    visible_cell_count = 0,
                    visible_cells = IntPtr.Zero
                };
                SentienceNative.sentience_brain_step(brain, ref obs, out SentienceCommandOutput cmd);
                Assert.AreEqual((byte)SentienceActionType.MoveE, cmd.action);
            }
            finally
            {
                SentienceNative.sentience_brain_destroy(brain);
            }
        }
    }
}
