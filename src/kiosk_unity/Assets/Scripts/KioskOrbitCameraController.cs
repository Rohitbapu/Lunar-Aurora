using System;
using System.Collections.Generic;
using UnityEngine;

namespace LunarAurora.Kiosk
{
    /// <summary>
    /// Damped orbit camera controller for the Pancha Rathas 3D compound scene:
    /// - No free walking: orbits damped pivot with zoom and ground-safe pitch limits.
    /// - Supports smooth fly-to transitions for Overview and all 5 stops + animal monoliths.
    /// - Idle Auto-Orbit "Attract Mode" engages smoothly after 30 s without input.
    /// - Guided Tour sequences Stops 1 -> 5 with configurable pause and backend focus sync;
    ///   stops immediately on Escape or any viewport click/drag/scroll.
    /// </summary>
    [RequireComponent(typeof(Camera))]
    public class KioskOrbitCameraController : MonoBehaviour
    {
        [Header("Compound Overview Pivot")]
        public Vector3 overviewPivot = new Vector3(1.6f, 2.2f, -9.0f);
        public float overviewDistance = 51.0f;
        public float overviewYawDeg = 58.0f;
        public float overviewPitchDeg = 25.0f;

        [Header("Damping & Clamp Limits")]
        public float minDistance = 4.2f;
        public float maxDistance = 85.0f;
        public float minPitchDeg = 6.0f;
        public float maxPitchDeg = 76.0f;
        public float orbitSensitivity = 0.28f;
        public float zoomSensitivity = 7.5f;
        public float pivotSmoothTime = 0.28f;
        public float angleSmoothSpeed = 7.5f;

        [Header("Idle Attract Mode & Guided Tour")]
        public float attractIdleThresholdSec = 30.0f;
        public float attractOrbitSpeedDegPerSec = 5.2f;
        public float guidedStopDwellSec = 5.5f;

        [Header("Interactive Targets")]
        public KioskMonumentTarget[] monumentTargets = new KioskMonumentTarget[0];
        public Func<Vector2, bool> isScreenPointOverUi;

        public event Action<KioskMonumentTarget> OnMonumentClicked;
        public event Action<KioskMonumentTarget, int> OnGuidedTourStepArrived;
        public event Action OnGuidedTourStopped;

        public bool IsAttractModeActive { get; private set; } = false;
        public bool IsGuidedTourActive { get; private set; } = false;
        public int GuidedTourCurrentIndex { get; private set; } = 0; // 1..5
        public float GuidedTourStepRemainingSec { get; private set; } = 0f;
        public Vector3 CurrentPivot => currentPivot;
        public float CurrentDistance => currentDistance;

        private Vector3 currentPivot;
        private Vector3 targetPivot;
        private Vector3 pivotVelocity;

        private float currentDistance;
        private float targetDistance;
        private float distanceVelocity;

        private float currentYaw;
        private float targetYaw;

        private float currentPitch;
        private float targetPitch;

        private bool isDragging = false;
        private Vector3 pointerDownPos;
        private Vector3 lastPointerPos;
        private Vector3 lastIdleMousePos;
        private float dragTotalPixels = 0f;
        private float idleSeconds = 0f;

        private readonly List<KioskMonumentTarget> orderedTourStops = new List<KioskMonumentTarget>(5);
        private float tourStepTimer = 0f;

        private Camera cachedCam;
        private KioskMonumentTarget activeTarget;

        void Awake()
        {
            cachedCam = GetComponent<Camera>();
            if (monumentTargets == null || monumentTargets.Length == 0)
            {
                monumentTargets = FindObjectsByType<KioskMonumentTarget>();
            }
            RebuildOrderedTourList();
            lastIdleMousePos = Input.mousePosition;
            SnapToOverview();
        }

        private void RebuildOrderedTourList()
        {
            orderedTourStops.Clear();
            if (monumentTargets == null) return;
            for (int step = 1; step <= 5; step++)
            {
                foreach (var t in monumentTargets)
                {
                    if (t != null && t.stopStep == step)
                    {
                        orderedTourStops.Add(t);
                        break;
                    }
                }
            }
        }

        public void RegisterUserActivity(bool cancelGuidedTour = false)
        {
            idleSeconds = 0f;
            IsAttractModeActive = false;
            if (cancelGuidedTour && IsGuidedTourActive)
            {
                StopGuidedTour();
            }
        }

        public void StartGuidedTour(float dwellSeconds = -1f)
        {
            if (orderedTourStops.Count == 0) RebuildOrderedTourList();
            if (orderedTourStops.Count == 0) return;

            if (dwellSeconds > 1.0f) guidedStopDwellSec = dwellSeconds;

            IsAttractModeActive = false;
            idleSeconds = 0f;
            IsGuidedTourActive = true;
            GuidedTourCurrentIndex = 0;
            AdvanceGuidedTourStep();
        }

        public void StopGuidedTour()
        {
            if (!IsGuidedTourActive) return;
            IsGuidedTourActive = false;
            GuidedTourCurrentIndex = 0;
            GuidedTourStepRemainingSec = 0f;
            tourStepTimer = 0f;
            OnGuidedTourStopped?.Invoke();
        }

        private void AdvanceGuidedTourStep()
        {
            if (GuidedTourCurrentIndex >= orderedTourStops.Count)
            {
                StopGuidedTour();
                FlyToOverview();
                return;
            }
            KioskMonumentTarget nextTarget = orderedTourStops[GuidedTourCurrentIndex];
            GuidedTourCurrentIndex++;
            tourStepTimer = guidedStopDwellSec;
            GuidedTourStepRemainingSec = tourStepTimer;
            FlyToTarget(nextTarget);
            OnGuidedTourStepArrived?.Invoke(nextTarget, nextTarget.stopStep);
        }

        public void SnapToOverview()
        {
            targetPivot = overviewPivot;
            currentPivot = overviewPivot;
            targetDistance = Mathf.Clamp(overviewDistance, minDistance, maxDistance);
            currentDistance = targetDistance;
            targetYaw = overviewYawDeg;
            currentYaw = overviewYawDeg;
            targetPitch = Mathf.Clamp(overviewPitchDeg, minPitchDeg, maxPitchDeg);
            currentPitch = targetPitch;
            ApplyCameraTransform();
        }

        public void FlyToOverview()
        {
            SetActiveTarget(null);
            targetPivot = overviewPivot;
            targetDistance = Mathf.Clamp(overviewDistance, minDistance, maxDistance);
            targetYaw = overviewYawDeg;
            targetPitch = Mathf.Clamp(overviewPitchDeg, minPitchDeg, maxPitchDeg);
        }

        public void FlyToTarget(KioskMonumentTarget target, bool snapImmediately = false)
        {
            if (target == null)
            {
                if (snapImmediately) SnapToOverview(); else FlyToOverview();
                return;
            }
            SetActiveTarget(target);
            targetPivot = target.GetFocusWorldPosition();
            targetDistance = Mathf.Clamp(target.idealOrbitDistance, minDistance, maxDistance);
            targetYaw = target.idealYawDeg;
            targetPitch = Mathf.Clamp(target.idealPitchDeg, minPitchDeg, maxPitchDeg);

            if (snapImmediately)
            {
                currentPivot = targetPivot;
                currentDistance = targetDistance;
                currentYaw = targetYaw;
                currentPitch = targetPitch;
                pivotVelocity = Vector3.zero;
                distanceVelocity = 0f;
                ApplyCameraTransform();
            }
        }

        public void SetPresetOrbitAngle(float yawDeg, float pitchDeg, float distanceOverride = -1f)
        {
            RegisterUserActivity(true);
            targetYaw = yawDeg;
            targetPitch = Mathf.Clamp(pitchDeg, minPitchDeg, maxPitchDeg);
            if (distanceOverride > 0f)
            {
                targetDistance = Mathf.Clamp(distanceOverride, minDistance, maxDistance);
            }
        }

        public KioskMonumentTarget GetActiveTarget() => activeTarget;

        private void SetActiveTarget(KioskMonumentTarget next)
        {
            if (activeTarget != null && activeTarget != next)
            {
                activeTarget.SetHighlighted(false);
            }
            activeTarget = next;
            if (activeTarget != null)
            {
                activeTarget.SetHighlighted(true);
            }
        }

        void Update()
        {
            float dt = Mathf.Min(Time.unscaledDeltaTime, 0.1f);

            if (IsGuidedTourActive && Input.GetKeyDown(KeyCode.Escape))
            {
                StopGuidedTour();
            }

            HandleOrbitAndClickInput();

            if (IsGuidedTourActive)
            {
                // Gentle cinematic sweep while paused at each stop
                targetYaw += 4.5f * dt;
                tourStepTimer -= dt;
                GuidedTourStepRemainingSec = Mathf.Max(0f, tourStepTimer);
                if (tourStepTimer <= 0f)
                {
                    AdvanceGuidedTourStep();
                }
            }
            else
            {
                UpdateIdleAttractMode(dt);
            }

            currentPivot = Vector3.SmoothDamp(currentPivot, targetPivot, ref pivotVelocity, pivotSmoothTime, Mathf.Infinity, dt);
            currentDistance = Mathf.SmoothDamp(currentDistance, targetDistance, ref distanceVelocity, pivotSmoothTime, Mathf.Infinity, dt);
            currentYaw = Mathf.LerpAngle(currentYaw, targetYaw, dt * angleSmoothSpeed);
            currentPitch = Mathf.Lerp(currentPitch, targetPitch, dt * angleSmoothSpeed);

            ApplyCameraTransform();
        }

        private void UpdateIdleAttractMode(float dt)
        {
            Vector3 curMouse = Input.mousePosition;
            bool mouseMoved = (curMouse - lastIdleMousePos).sqrMagnitude > 4.0f;
            lastIdleMousePos = curMouse;

            if (mouseMoved || Input.anyKeyDown || Mathf.Abs(Input.GetAxis("Mouse ScrollWheel")) > 0.0005f)
            {
                idleSeconds = 0f;
                IsAttractModeActive = false;
                return;
            }

            idleSeconds += dt;
            if (idleSeconds >= attractIdleThresholdSec)
            {
                if (!IsAttractModeActive)
                {
                    IsAttractModeActive = true;
                    SetActiveTarget(null);
                    targetPivot = overviewPivot;
                    targetDistance = Mathf.Clamp(overviewDistance, minDistance, maxDistance);
                    targetPitch = Mathf.Clamp(overviewPitchDeg, minPitchDeg, maxPitchDeg);
                }
                targetYaw += attractOrbitSpeedDegPerSec * dt;
            }
        }

        private void HandleOrbitAndClickInput()
        {
            Vector2 pointerScreen = Input.mousePosition;
            bool overUi = isScreenPointOverUi != null && isScreenPointOverUi(pointerScreen);

            if (Input.GetMouseButtonDown(0) || Input.GetMouseButtonDown(1))
            {
                RegisterUserActivity(false);
                if (!overUi)
                {
                    if (IsGuidedTourActive) StopGuidedTour();
                    isDragging = true;
                    pointerDownPos = Input.mousePosition;
                    lastPointerPos = Input.mousePosition;
                    dragTotalPixels = 0f;
                }
            }

            if (isDragging && (Input.GetMouseButton(0) || Input.GetMouseButton(1)))
            {
                Vector3 delta = Input.mousePosition - lastPointerPos;
                lastPointerPos = Input.mousePosition;
                dragTotalPixels += delta.magnitude;

                targetYaw += delta.x * orbitSensitivity;
                targetPitch = Mathf.Clamp(targetPitch - delta.y * orbitSensitivity * 0.78f, minPitchDeg, maxPitchDeg);
            }

            if (isDragging && (Input.GetMouseButtonUp(0) || Input.GetMouseButtonUp(1)))
            {
                bool wasClick = Input.GetMouseButtonUp(0) && dragTotalPixels < 6.0f && !overUi;
                isDragging = false;
                if (wasClick)
                {
                    TrySelectUnderCursor(pointerDownPos);
                }
            }

            if (!overUi)
            {
                float scroll = Input.GetAxis("Mouse ScrollWheel");
                if (Mathf.Abs(scroll) > 0.0005f)
                {
                    RegisterUserActivity(true);
                    targetDistance = Mathf.Clamp(targetDistance - scroll * zoomSensitivity, minDistance, maxDistance);
                }
            }
        }

        private void TrySelectUnderCursor(Vector3 screenPos)
        {
            if (cachedCam == null) cachedCam = GetComponent<Camera>();
            if (cachedCam == null) return;

            Ray ray = cachedCam.ScreenPointToRay(screenPos);
            if (Physics.Raycast(ray, out RaycastHit hit, 180f))
            {
                KioskMonumentTarget hitTarget = hit.collider.GetComponentInParent<KioskMonumentTarget>();
                if (hitTarget != null)
                {
                    FlyToTarget(hitTarget);
                    OnMonumentClicked?.Invoke(hitTarget);
                }
            }
        }

        private void ApplyCameraTransform()
        {
            Quaternion rot = Quaternion.Euler(currentPitch, currentYaw, 0f);
            Vector3 offset = rot * new Vector3(0f, 0f, -currentDistance);
            Vector3 camPos = currentPivot + offset;
            if (camPos.y < 0.75f) camPos.y = 0.75f;
            transform.position = camPos;
            transform.LookAt(currentPivot, Vector3.up);
        }
    }
}
