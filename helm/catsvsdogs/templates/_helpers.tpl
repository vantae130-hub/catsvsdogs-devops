{{/* Reusable pieces of template. Files starting with "_" create no Kubernetes objects. */}}

{{/* Object name: <release>-catsvsdogs */}}
{{- define "catsvsdogs.fullname" -}}
{{ .Release.Name }}-{{ .Chart.Name }}
{{- end }}

{{/* Labels that connect the Service and the Deployment to the Pods */}}
{{- define "catsvsdogs.selectorLabels" -}}
app.kubernetes.io/name: {{ .Chart.Name }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{/* Labels added to every object */}}
{{- define "catsvsdogs.labels" -}}
{{ include "catsvsdogs.selectorLabels" . }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ .Chart.Name }}-{{ .Chart.Version }}
{{- end }}
