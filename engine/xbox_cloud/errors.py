# Copyright (C) 2026 LotteWS. GNU GPL v3; see LICENSE.
"""Turns what went wrong in the Xbox cloud branch into a code the page can explain.

Before 1.51.0 everything that wasn't already an xbox_* code became xbox_cloud_failed ("Check the Xbox app account"),
and the real reason only reached the job log. classify() maps the broker's and the service's common failures to their
own codes; anything it doesn't recognise still ends as xbox_cloud_failed. The detail (for the job log) never holds a
token: the broker and transport already strip those before a message is made."""
import re

from .common import ToolError


class CodedError(ToolError):
    """A failure that already knows its xbox_* code, with a short detail for the log."""
    def __init__(self, code, detail=''):
        super().__init__(detail or code)
        self.code, self.detail = code, detail


# Reasons the broker script itself throws (native_storage_broker.ps1 copies only these into its state file). A script's
# own throw is a RuntimeException, whose HRESULT is always 0x80131501 (COR_E_SYSTEM): the reason says what happened.
# "Native server profile verification failed" means an account IS signed in and the Xbox app signed the request, but
# Xbox Live answered the profile check with something other than 200 (#160, 1.52.0); it was xbox_signed_out before
# 1.53.0, which told people who were signed in to sign in.
BROKER_REASONS = {
    'No Xbox app account is signed in': 'xbox_signed_out',
    'Native server profile verification failed': 'xbox_profile_check_failed',
    'Selected Xbox app account mismatch': 'xbox_account_changed',
    'Native profile identity mismatch': 'xbox_account_changed',
    'Native authentication timed out': 'xbox_broker_timeout',
}

# .NET exception types that mean the Xbox app's sign-in libraries (Gaming Services) are missing or too old.
MISSING_PARTS = ('TypeLoadException', 'FileNotFoundException', 'FileLoadException', 'TypeInitializationException',
                 'MissingMethodException', 'BadImageFormatException')
# HRESULTs from those libraries: class not registered, no such interface, Gaming Services not installed.
MISSING_HRESULTS = {'0x80040154', '0x80004002', '0x80070002', '0x80073CF3', '0x80073D19'}
# Not signed in / no user / user cancelled the silent sign-in.
SIGNED_OUT_HRESULTS = {'0x8015DC09', '0x8015DC0A', '0x8015DC12', '0x8015DC13', '0x89235172', '0x89235175', '0x800704C7'}

CHANGED = ('Cloud save changed since download', 'Concurrent cloud modification', 'Cloud changed while preparing',
           'Container changed while downloading', 'Container index changed during backup')


def broker_init(state):
    """The code for a broker that wrote an error into its state file instead of becoming ready."""
    reason = str(state.get('reason') or '')
    if reason == 'Native server profile verification failed':
        # the broker already asked again after a pause; a busy or broken service says so (profileStatus, 1.53.0)
        try:
            status = int(state.get('profileStatus'))
        except (TypeError, ValueError):
            status = 0
        if status == 429 or 500 <= status <= 599:
            return 'xbox_service_busy'
    if reason in BROKER_REASONS:
        return BROKER_REASONS[reason]
    kind = str(state.get('errorType') or '').rsplit('.', 1)[-1]
    hresult = str(state.get('hresult') or '').upper().replace('0X', '0x')
    if kind in MISSING_PARTS or hresult in MISSING_HRESULTS:
        return 'xbox_gaming_services'
    if hresult in SIGNED_OUT_HRESULTS:
        return 'xbox_signed_out'
    if state.get('stage') == 'ProfileCheck':
        # the profile check's own request failed: signing it (the Xbox app's sign-in) or sending it (the network)
        if state.get('requestStage') == 'GetNativeCredentials':
            return 'xbox_signin_expired'
        if state.get('requestStage') == 'HttpSend':
            return 'xbox_network'
    return 'xbox_broker_failed'


def arch_summary(arch):
    """One log line from the broker's architecture report (1.55.0): the processor the broker ran as and what the Xbox
    app's sign-in library was built for. Everything is shortened and stripped to plain characters first."""
    if not isinstance(arch, dict):
        return ''
    def clean(v, n=80):
        return re.sub(r'[^A-Za-z0-9 .:_()+/-]', '', str(v))[:n]
    parts = []
    if arch.get('process'):
        parts.append('broker ' + clean(arch['process']))
    if arch.get('os'):
        parts.append('OS ' + clean(arch['os']))
    if arch.get('hostMachine'):
        parts.append('powershell.exe ' + clean(arch['hostMachine']))
    if arch.get('powershell'):
        parts.append('PS ' + clean(arch['powershell'], 20))
    libs = arch.get('libraries')
    if isinstance(libs, str):
        libs = [libs]
    if isinstance(libs, list) and libs:
        parts.append('libraries ' + ', '.join(clean(x, 60) for x in libs[:6]))
    elif libs is not None:
        parts.append('no sign-in library found')
    return 'arch: ' + '; '.join(parts) if parts else ''


def broker_detail(state):
    """The job log's line for a broker that failed to start: what it threw, and how far it got (1.53.0, #160)."""
    parts = [str(state.get('hresult')), str(state.get('errorType'))]
    if state.get('reason'):
        parts.append(str(state['reason']))
    if state.get('profileStatus') is not None:
        parts.append('HTTP ' + str(state['profileStatus']))
    if state.get('profileXErr'):
        parts.append('x-err ' + str(state['profileXErr']))
    if state.get('profileAttempts'):
        parts.append('tries ' + str(state['profileAttempts']) + (' (new token)' if state.get('forceRefresh') else ''))
    where = [str(state['stage'])] if state.get('stage') else []
    if state.get('requestStage') and not state.get('reason'):
        where.append(str(state['requestStage']))
    if state.get('errorLine'):
        where.append('line ' + str(state['errorLine']))
    if where:
        parts.append(' '.join(where))
    if state.get('languageMode') and state['languageMode'] != 'FullLanguage':
        parts.append('PowerShell ' + str(state['languageMode']))    # a PC policy (AppLocker, WDAC) limits scripts
    summary = arch_summary(state.get('arch'))
    if summary:
        parts.append(summary)
    return 'Native broker initialization failed: ' + ' / '.join(parts)


def from_status(status):
    status = int(status)
    if status in (401, 403):
        return 'xbox_cloud_denied'
    if status == 404:
        return 'xbox_cloud_not_found'
    if status in (409, 412):
        return 'xbox_cloud_changed'
    if status == 429 or 500 <= status <= 599:
        return 'xbox_service_busy'
    return None


def classify(exc):
    """(code, detail) for an exception from the Xbox cloud branch."""
    if isinstance(exc, CodedError):
        return exc.code, exc.detail
    text = str(exc)
    if re.fullmatch(r'xbox_[a-z_]+|busy', text):
        return text, ''
    status = getattr(exc, 'status', None)
    if status is None:
        m = re.search(r'\bHTTP (\d{3})\b', text)
        status = m and m.group(1)
    code = from_status(status) if status else None
    if code:
        return code, text
    if 'network failure' in text:
        return 'xbox_network', text
    if any(s in text for s in CHANGED):
        return 'xbox_cloud_changed', text
    if text.startswith('Native request failed'):
        # "<hresult> / <stage> / <type> / <message>": signing happens in GetNativeCredentials, sending in HttpSend.
        if '/ GetNativeCredentials /' in text:
            return 'xbox_signin_expired', text
        if '/ HttpSend /' in text:
            return 'xbox_network', text
    if text.startswith(('Native broker disconnected', 'Native broker connection is closed',
                        'Native broker session is not authenticated')):
        return 'xbox_broker_closed', text
    return 'xbox_cloud_failed', text
