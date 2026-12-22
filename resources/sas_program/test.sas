/*
# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
*/

data _null_;
call sleep(120,1);
proc print data=sashelp.class;
run;