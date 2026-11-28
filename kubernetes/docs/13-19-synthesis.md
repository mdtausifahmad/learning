# Synthesis · Trace one request to `web`

Use this trace after Lessons 13–19. It separates name lookup, API discovery, and the application data path.

![Excalidraw: Service and EndpointSlice API state feeds DNS and Node forwarding; DNS query and answer are separate from the green application request path. Gateway or Ingress, configuration delivery and enforced NetworkPolicy add distinct responsibilities.](../diagrams/13-19-synthesis.png)

[Full-size diagram](../diagrams/13-19-synthesis.png) · [Vector SVG](../diagrams/13-19-synthesis.svg) · [Editable Excalidraw](../diagrams/13-19-synthesis.excalidraw)

The dotted arrows are control or policy relationships; application packets do not make a per-request trip through the API server or DNS. A name resolving successfully does not prove that the listener, policy, route, or application is healthy.

**Prediction:** If DNS returns the expected Service address but the request times out, which parts of the path still need evidence?

[Back to the learning journey](../README.md) · [Lesson 19](19-secrets.md)
