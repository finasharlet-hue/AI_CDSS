"""Report export routes (CSV downloads built from the local database)"""
import csv
import io
from collections import defaultdict
from datetime import datetime
from flask import Response, jsonify
from . import reports_bp
from .auth import get_token_from_request, verify_token
from ..models import Patient, Diagnosis


def _check_auth():
    token = get_token_from_request()
    if not token:
        return jsonify({'error': 'No token provided'}), 401
    if not verify_token(token):
        return jsonify({'error': 'Invalid or expired token'}), 401
    return None


def _fmt_date(value):
    if not value:
        return ''
    if isinstance(value, datetime):
        return value.strftime('%d %b %Y')
    return str(value)


def _fmt_datetime(value):
    if not value:
        return ''
    if isinstance(value, datetime):
        return value.strftime('%d %b %Y %H:%M')
    return str(value)


def _csv_response(filename, header, rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(header)
    writer.writerows(rows)
    stamp = datetime.now().strftime('%Y%m%d')
    response = Response(buffer.getvalue(), mimetype='text/csv; charset=utf-8')
    response.headers['Content-Disposition'] = (
        f'attachment; filename="{filename}_{stamp}.csv"'
    )
    return response


def _group_analyses(rows):
    """Group diagnosis rows that were saved by one analysis."""
    groups = []
    ordered = sorted(rows, key=lambda r: r.diagnosis_date or datetime.min)
    for row in ordered:
        if groups:
            group = groups[-1]
            last = group[-1]
            same_patient = row.registration_id == last.registration_id
            same_symptoms = (row.symptoms or '') == (last.symptoms or '')
            close_in_time = (
                row.diagnosis_date and last.diagnosis_date
                and abs((row.diagnosis_date - last.diagnosis_date).total_seconds()) <= 10
            )
            if same_patient and same_symptoms and close_in_time:
                group.append(row)
                continue
        groups.append([row])
    return groups


@reports_bp.route('/demographics', methods=['GET'])
def demographics_report():
    auth_error = _check_auth()
    if auth_error:
        return auth_error
    try:
        patients = Patient.query.order_by(Patient.registration_id.asc()).all()
        header = [
            'Registration ID', 'Full name', 'Date of birth', 'Age', 'Gender',
            'Phone', 'Email', 'Address', 'Blood type', 'Allergies', 'Status',
            'Registered date',
        ]
        rows = [
            [
                p.registration_id, p.name or '',
                p.date_of_birth.isoformat() if p.date_of_birth else '',
                p.age if p.age is not None else '',
                p.gender or '', p.phone or '', p.email or '', p.address or '',
                p.blood_type or '', p.allergies or '', p.status or '',
                _fmt_date(p.registered_date),
            ]
            for p in patients
        ]
        return _csv_response('patient_demographics', header, rows)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@reports_bp.route('/diseases', methods=['GET'])
def diseases_report():
    auth_error = _check_auth()
    if auth_error:
        return auth_error
    try:
        diagnoses = Diagnosis.query.all()
        stats = defaultdict(lambda: {'count': 0, 'confidence_sum': 0.0, 'latest': None})
        for d in diagnoses:
            key = d.disease or 'Unknown'
            entry = stats[key]
            entry['count'] += 1
            entry['confidence_sum'] += float(d.confidence or 0)
            if d.diagnosis_date and (entry['latest'] is None or d.diagnosis_date > entry['latest']):
                entry['latest'] = d.diagnosis_date
        header = [
            'Suggested condition', 'Diagnosis records',
            'Average confidence (%)', 'Latest date',
        ]
        rows = []
        for disease, entry in sorted(
            stats.items(), key=lambda item: (-item[1]['count'], item[0].lower())
        ):
            avg = round(entry['confidence_sum'] / entry['count'], 1) if entry['count'] else 0
            rows.append([disease, entry['count'], avg, _fmt_date(entry['latest'])])
        return _csv_response('disease_distribution', header, rows)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@reports_bp.route('/monthly', methods=['GET'])
def monthly_report():
    auth_error = _check_auth()
    if auth_error:
        return auth_error
    try:
        diagnoses = Diagnosis.query.all()
        by_month = defaultdict(list)
        for d in diagnoses:
            if not d.diagnosis_date:
                continue
            by_month[d.diagnosis_date.strftime('%Y-%m')].append(d)
        header = ['Month', 'Diagnosis records', 'AI analyses', 'Unique patients']
        rows = []
        for month in sorted(by_month.keys()):
            month_rows = by_month[month]
            analyses = len(_group_analyses(month_rows))
            patients = len({r.registration_id for r in month_rows})
            rows.append([month, len(month_rows), analyses, patients])
        return _csv_response('monthly_statistics', header, rows)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@reports_bp.route('/risk', methods=['GET'])
def risk_report():
    auth_error = _check_auth()
    if auth_error:
        return auth_error
    try:
        diagnoses = Diagnosis.query.order_by(Diagnosis.diagnosis_date.desc()).all()
        high_risk = [
            d for d in diagnoses
            if (d.risk_level or '').upper() in ('HIGH', 'CRITICAL')
        ]
        header = [
            'Patient', 'Registration ID', 'Suggested condition',
            'Confidence (%)', 'Risk level', 'Date',
        ]
        rows = [
            [
                d.patient_name or '',
                d.registration_id,
                d.disease or '',
                round(float(d.confidence or 0)),
                (d.risk_level or '').upper(),
                _fmt_datetime(d.diagnosis_date),
            ]
            for d in high_risk
        ]
        return _csv_response('risk_analysis', header, rows)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
